"""Event outcome equations (Bernoulli compromise / exposure)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config import AblationConfig, SimulationParams
from .education import EducationState
from .household import MemberState
from .rng_streams import bernoulli
from .trace import TraceEvent


@dataclass
class EventOutcome:
  event_id: str
  kind: str
  target_member_idx: int
  potential_loss: float
  realized_loss: float
  compromise: bool
  exposure: bool
  detected: bool
  false_positive: bool
  alert: bool
  time_to_detection: Optional[float]
  time_to_containment: Optional[float]
  propagated: bool
  education_intervention: bool
  policy_change: bool
  coordination_event: bool


def security_success_probability(
  q_ij: float,
  p_det: float,
  p_auto_block: float,
  c_i: float,
) -> float:
  """P(success) = q * [1 - p_det * (p_auto + (1-p_auto)*c)]."""
  response = p_det * (p_auto_block + (1.0 - p_auto_block) * c_i)
  return clip(q_ij * (1.0 - response))


def privacy_exposure_probability(
  q_exposure: float,
  p_enforce: float,
  enforcement_success: float,
) -> float:
  return clip(q_exposure * (1.0 - p_enforce * enforcement_success))


def clip(x: float) -> float:
  return max(0.0, min(1.0, x))


def process_event(
  master_seed: int,
  event: TraceEvent,
  member: MemberState,
  config: AblationConfig,
  params: SimulationParams,
  edu: EducationState,
  prev_timestamp: float,
  temp_enforce_boost: float,
  temp_compliance_boost: float,
) -> EventOutcome:
  delta_t = max(0.0, event.timestamp - prev_timestamp)
  edu.decay(member, delta_t)

  c_i = clip(edu.compliance(member) + temp_compliance_boost)
  q_i = edu.susceptibility(member)
  attack_scale = max(0.0, float(getattr(params, "attack_intensity", 1.0)))

  potential = clip(event.severity * attack_scale) if event.kind != "benign" else 0.0
  q_event = clip(event.q_base * attack_scale)
  realized = 0.0
  compromise = False
  exposure = False
  detected = False
  false_positive = False
  alert = False
  propagated = False
  education_intervention = False
  policy_change = False
  coordination_event = False
  t_detect: Optional[float] = None
  t_contain: Optional[float] = None

  if event.kind == "benign":
    if config.security_enabled:
      false_positive = bernoulli(master_seed, event.event_id, "fp", params.p_fp)
      if false_positive:
        alert = True
    return EventOutcome(
      event_id=event.event_id,
      kind=event.kind,
      target_member_idx=event.target_member_idx,
      potential_loss=0.0,
      realized_loss=0.0,
      compromise=False,
      exposure=False,
      detected=False,
      false_positive=false_positive,
      alert=alert,
      time_to_detection=None,
      time_to_containment=None,
      propagated=False,
      education_intervention=False,
      policy_change=False,
      coordination_event=False,
    )

  if event.kind in ("phishing", "malware"):
    p_det = params.p_det if config.security_enabled else 0.0
    p_auto = params.p_auto_block if config.security_enabled else 0.0
    # Relative to unscaled profile q0_ref so baseline_susceptibility_scale
    # (and education-reduced q_i) affect absolute attack success. When
    # scale=1 and L=0, q_i == q0_ref ⇒ q_ij == q_event (baseline preserved).
    q_ref = float(getattr(member, "q0_ref", 0.0) or member.q0)
    q_ij = clip(q_event * (q_i / max(q_ref, 1e-9)))
    p_succ = security_success_probability(q_ij, p_det, p_auto, c_i)

    compromise = bernoulli(master_seed, event.event_id, "compromise", p_succ)
    if config.security_enabled:
      detected = bernoulli(master_seed, event.event_id, "detection", p_det)
      if detected:
        alert = True
        t_detect = event.timestamp + uniform_offset(master_seed, event.event_id, "t_detect")
        if not compromise or bernoulli(master_seed, event.event_id, "contain", p_auto + (1 - p_auto) * c_i):
          t_contain = t_detect + uniform_offset(master_seed, event.event_id, "t_contain", 0.5, 3.0)
    realized = potential if compromise else 0.0
    if compromise and event.kind == "malware":
      propagated = bernoulli(master_seed, event.event_id, "propagate", 0.15)

  elif event.kind == "privacy":
    p_enf = params.p_enforce if config.privacy_enabled else 0.0
    enf_succ = params.enforcement_success if config.privacy_enabled else 0.0
    p_enf_eff = clip(p_enf + temp_enforce_boost)
    p_exp = privacy_exposure_probability(q_event, p_enf_eff, enf_succ)
    exposure = bernoulli(master_seed, event.event_id, "exposure", p_exp)
    realized = potential if exposure else 0.0
    if config.privacy_enabled and exposure:
      alert = True

  return EventOutcome(
    event_id=event.event_id,
    kind=event.kind,
    target_member_idx=event.target_member_idx,
    potential_loss=potential,
    realized_loss=realized,
    compromise=compromise,
    exposure=exposure,
    detected=detected,
    false_positive=false_positive,
    alert=alert,
    time_to_detection=t_detect,
    time_to_containment=t_contain,
    propagated=propagated,
    education_intervention=education_intervention,
    policy_change=policy_change,
    coordination_event=coordination_event,
  )


def uniform_offset(master_seed: int, event_id: str, decision: str, lo: float = 0.1, hi: float = 2.0) -> float:
  from .rng_streams import uniform
  return lo + (hi - lo) * uniform(master_seed, event_id, decision)
