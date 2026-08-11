"""Household simulator: replay exogenous traces under ablation configurations."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional

from .config import AblationConfig, SimulationParams
from .education import EducationManager, EducationParams
from .events import process_event
from .household import HouseholdProfile, MemberState
from .integration import (
  IntegrationEffects,
  IntegrationMechanismFlags,
  apply_integration_after_event,
  apply_local_education,
)
from .trace import ExogenousTrace


@dataclass
class ReplicationResult:
  replication_id: int
  seed: int
  configuration: str
  scenario: str
  household_profile: str
  residual_loss: float
  security_nrl: float
  privacy_nrl: float
  compromise_count: int
  compromise_probability: float
  privacy_exposure_count: int
  time_to_detection_mean: float
  time_to_containment_mean: float
  cross_device_propagation: int
  true_positive_count: int
  false_positive_count: int
  alert_count: int
  # Education stages (precise terminology)
  education_triggered_count: int
  education_offered_count: int
  education_accepted_count: int
  education_completed_count: int
  education_ignored_count: int
  education_duplicate_suppressed_count: int
  education_queue_full_suppressed_count: int
  completion_burden: float
  # Legacy alias: completed modules only
  education_intervention_count: int
  policy_change_count: int
  coordination_event_count: int
  unnecessary_policy_change_count: int
  benign_action_block_count: int
  mean_alert_fatigue: float
  mean_learning_state: float
  final_learning_state: float
  mean_compliance: float
  mean_susceptibility: float
  total_potential_loss: float
  total_realized_loss: float
  security_realized_loss: float
  privacy_realized_loss: float
  security_potential_loss: float
  privacy_potential_loss: float

  def to_csv_row(self) -> Dict[str, Any]:
    return asdict(self)


class _EduAdapter:
  """Minimal adapter so process_event can call decay/compliance/susceptibility."""

  def __init__(self, mgr: EducationManager):
    self.mgr = mgr

  def decay(self, member: MemberState, delta_t: float) -> None:
    member.L = max(0.0, min(1.0, member.L * __import__("math").exp(-self.mgr.params.delta_decay * delta_t)))

  def compliance(self, member: MemberState) -> float:
    return self.mgr.compliance(member)

  def susceptibility(self, member: MemberState) -> float:
    return self.mgr.susceptibility(member)


class HouseholdSimulator:
  def __init__(
    self,
    params: SimulationParams,
    mechanisms: Optional[IntegrationMechanismFlags] = None,
  ):
    params.validate()
    self.params = params
    self.mechanisms = mechanisms

  def _edu_params(self) -> EducationParams:
    p = self.params
    return EducationParams(
      eta_edu=p.eta_edu,
      delta_decay=p.delta_decay,
      kappa_c=p.kappa_c,
      kappa_q=p.kappa_q,
      p_accept_base=p.p_accept_base,
      p_complete_base=p.p_complete_base,
      cooldown_events=p.cooldown_events,
      max_prompts_per_member=p.max_prompts_per_member,
      max_queue=p.max_edu_queue,
      education_fatigue_coef=p.education_fatigue_coef,
      completion_fatigue_form=getattr(p, "completion_fatigue_form", "linear"),
      cross_member_relevance=p.cross_member_relevance,
      cross_member_eta_scale=p.cross_member_eta_scale,
    )

  def _clone_members(self, profile: HouseholdProfile) -> List[MemberState]:
    members = [deepcopy(m) for m in profile.members]
    cs = self.params.baseline_compliance_scale
    qs = self.params.baseline_susceptibility_scale
    for m in members:
      # Preserve profile baseline as the relative-q reference so susceptibility
      # scale changes absolute risk without cancelling in q_i / q0_ref.
      if getattr(m, "q0_ref", 0.0) <= 0.0:
        m.q0_ref = m.q0
      m.c0 = max(0.05, min(0.95, m.c0 * cs))
      m.q0 = max(0.05, min(0.95, m.q0_ref * qs))
    return members

  def run_replication(
    self,
    replication_id: int,
    config: AblationConfig,
    profile: HouseholdProfile,
    trace: ExogenousTrace,
  ) -> ReplicationResult:
    members = self._clone_members(profile)
    for m in members:
      m.L = 0.0

    edu_mgr = EducationManager(params=self._edu_params())
    if not config.education_enabled:
      edu_mgr.params.eta_edu = 0.0
      edu_mgr.params.p_complete_base = 0.0
      edu_mgr.params.p_accept_base = 0.0

    edu_adapter = _EduAdapter(edu_mgr)
    effects = IntegrationEffects()
    prev_ts = 0.0

    sec_potential = sec_realized = 0.0
    priv_potential = priv_realized = 0.0
    compromise_count = exposure_count = propagation = 0
    tp = fp = alerts = 0
    t_detect_vals: List[float] = []
    t_contain_vals: List[float] = []
    fatigue_samples: List[float] = []
    L_samples: List[float] = []
    c_samples: List[float] = []
    q_samples: List[float] = []

    for event in trace.events:
      edu_mgr.event_index += 1
      member = members[event.target_member_idx]
      outcome = process_event(
        trace.seed,
        event,
        member,
        config,
        self.params,
        edu_adapter,
        prev_ts,
        effects.enforce_boost,
        effects.compliance_boost * (1.0 - effects.alert_fatigue),
      )

      outcome = apply_local_education(outcome, config, edu_mgr, member, trace.seed)

      total_pot_so_far = sec_potential + priv_potential
      total_real_so_far = sec_realized + priv_realized
      cum_norm = total_real_so_far / total_pot_so_far if total_pot_so_far > 1e-12 else 0.0

      outcome = apply_integration_after_event(
        outcome,
        config,
        self.params,
        members,
        event.target_member_idx,
        edu_mgr,
        cum_norm,
        effects,
        self.mechanisms,
        seed=trace.seed,
      )

      if event.kind in ("phishing", "malware"):
        sec_potential += outcome.potential_loss
        sec_realized += outcome.realized_loss
        if outcome.compromise:
          compromise_count += 1
        if outcome.detected and outcome.compromise:
          tp += 1
        if outcome.detected and outcome.time_to_detection is not None:
          t_detect_vals.append(outcome.time_to_detection - event.timestamp)
        if outcome.time_to_containment is not None:
          t_contain_vals.append(outcome.time_to_containment - event.timestamp)
        if outcome.propagated:
          propagation += 1
      elif event.kind == "privacy":
        priv_potential += outcome.potential_loss
        priv_realized += outcome.realized_loss
        if outcome.exposure:
          exposure_count += 1

      if outcome.false_positive:
        fp += 1
      if outcome.alert:
        alerts += 1

      fatigue_samples.append(effects.alert_fatigue)
      L_samples.append(sum(m.L for m in members) / len(members))
      c_samples.append(edu_mgr.compliance(member))
      q_samples.append(edu_mgr.susceptibility(member))
      prev_ts = event.timestamp

    w_s, w_p = self.params.security_loss_weight, self.params.privacy_loss_weight
    security_nrl = sec_realized / sec_potential if sec_potential > 1e-12 else 0.0
    privacy_nrl = priv_realized / priv_potential if priv_potential > 1e-12 else 0.0
    total_realized = w_s * sec_realized + w_p * priv_realized
    weighted_potential = w_s * sec_potential + w_p * priv_potential
    residual = total_realized / weighted_potential if weighted_potential > 1e-12 else 0.0

    n_attack_events = sum(1 for e in trace.events if e.kind in ("phishing", "malware"))
    compromise_prob = compromise_count / n_attack_events if n_attack_events else 0.0
    ctr = edu_mgr.counters

    def _mean(xs: List[float]) -> float:
      return round(sum(xs) / len(xs), 6) if xs else 0.0

    final_L = sum(m.L for m in members) / len(members)

    return ReplicationResult(
      replication_id=replication_id,
      seed=trace.seed,
      configuration=config.name,
      scenario=trace.scenario,
      household_profile=profile.profile_id,
      residual_loss=round(residual, 6),
      security_nrl=round(security_nrl, 6),
      privacy_nrl=round(privacy_nrl, 6),
      compromise_count=compromise_count,
      compromise_probability=round(compromise_prob, 6),
      privacy_exposure_count=exposure_count,
      time_to_detection_mean=_mean(t_detect_vals),
      time_to_containment_mean=_mean(t_contain_vals),
      cross_device_propagation=propagation,
      true_positive_count=tp,
      false_positive_count=fp,
      alert_count=alerts,
      education_triggered_count=ctr.education_triggered_count,
      education_offered_count=ctr.education_offered_count,
      education_accepted_count=ctr.education_accepted_count,
      education_completed_count=ctr.education_completed_count,
      education_ignored_count=ctr.education_ignored_count,
      education_duplicate_suppressed_count=ctr.education_duplicate_suppressed_count,
      education_queue_full_suppressed_count=ctr.education_queue_full_suppressed_count,
      completion_burden=round(ctr.completion_burden, 6),
      education_intervention_count=ctr.education_completed_count,
      policy_change_count=effects.policy_change_count,
      coordination_event_count=effects.coordination_event_count,
      unnecessary_policy_change_count=effects.unnecessary_policy_change_count,
      benign_action_block_count=effects.benign_action_block_count,
      mean_alert_fatigue=_mean(fatigue_samples),
      mean_learning_state=_mean(L_samples),
      final_learning_state=round(final_L, 6),
      mean_compliance=_mean(c_samples),
      mean_susceptibility=_mean(q_samples),
      total_potential_loss=round(weighted_potential, 6),
      total_realized_loss=round(total_realized, 6),
      security_realized_loss=round(sec_realized, 6),
      privacy_realized_loss=round(priv_realized, 6),
      security_potential_loss=round(sec_potential, 6),
      privacy_potential_loss=round(priv_potential, 6),
    )
