"""Local education + M8 integration signalling (no hidden parameter bonuses)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .config import AblationConfig, SimulationParams
from .education import EducationManager
from .events import EventOutcome
from .household import MemberState


@dataclass
class IntegrationMechanismFlags:
  """Sub-ablation of the integration layer (I0--I7)."""

  broadcast: bool = False
  policy: bool = False
  education_cross: bool = False

  @staticmethod
  def none() -> "IntegrationMechanismFlags":
    return IntegrationMechanismFlags(False, False, False)

  @staticmethod
  def full() -> "IntegrationMechanismFlags":
    return IntegrationMechanismFlags(True, True, True)


MECHANISM_CONFIGS = {
  "I0": IntegrationMechanismFlags.none(),
  "I1": IntegrationMechanismFlags(True, False, False),
  "I2": IntegrationMechanismFlags(False, True, False),
  "I3": IntegrationMechanismFlags(False, False, True),
  "I4": IntegrationMechanismFlags(True, True, False),
  "I5": IntegrationMechanismFlags(True, False, True),
  "I6": IntegrationMechanismFlags(False, True, True),
  "I7": IntegrationMechanismFlags.full(),
}


@dataclass
class IntegrationEffects:
  policy_change_count: int = 0
  coordination_event_count: int = 0
  unnecessary_policy_change_count: int = 0
  benign_action_block_count: int = 0
  enforce_boost: float = 0.0
  compliance_boost: float = 0.0
  boost_remaining_events: int = 0
  alert_fatigue: float = 0.0
  consecutive_alerts: int = 0


def apply_local_education(
  outcome: EventOutcome,
  config: AblationConfig,
  edu_mgr: EducationManager,
  member: MemberState,
  seed: int,
) -> EventOutcome:
  """Member-local education when education component is enabled (M3/M5/M6/M7/M8).

  Stages: trigger → offer → accept → complete → learning.
  Does NOT require integration.
  """
  if not config.education_enabled:
    return outcome

  trigger = (
    outcome.compromise
    or outcome.exposure
    or (outcome.detected and outcome.alert)
  )
  if not trigger:
    return outcome

  stages = edu_mgr.process_prompt(
    member=member,
    kind=outcome.kind,
    is_target=True,
    seed=seed,
    event_id=outcome.event_id,
    eta_scale=1.0,
  )
  outcome.education_intervention = stages["completed"]
  return outcome


def apply_integration_after_event(
  outcome: EventOutcome,
  config: AblationConfig,
  params: SimulationParams,
  members: List[MemberState],
  target_idx: int,
  edu_mgr: EducationManager,
  cumulative_normalized_loss: float,
  effects: IntegrationEffects,
  mechanisms: Optional[IntegrationMechanismFlags] = None,
  seed: int = 0,
) -> EventOutcome:
  """M8 cross-member / cross-component signalling on cloned members.

  Broadcast is informational only unless paired with policy or education_cross.
  """
  if not config.integration_enabled:
    return outcome

  mech = mechanisms or IntegrationMechanismFlags.full()

  event_trigger = bool(
    outcome.compromise or outcome.exposure or (outcome.detected and outcome.alert)
  )

  # Informational broadcasting: logs/displays shared context; no direct NRL effect
  if event_trigger and mech.broadcast:
    effects.coordination_event_count += 1
    outcome.coordination_event = True

  if effects.boost_remaining_events > 0:
    effects.boost_remaining_events -= 1
    if effects.boost_remaining_events == 0:
      effects.enforce_boost = 0.0
      effects.compliance_boost = 0.0

  if outcome.alert:
    effects.consecutive_alerts += 1
  else:
    effects.consecutive_alerts = max(0, effects.consecutive_alerts - 1)

  if effects.consecutive_alerts >= params.alert_fatigue_threshold:
    effects.alert_fatigue = min(1.0, effects.alert_fatigue + params.alert_fatigue_increment)

  if mech.policy:
    if event_trigger and cumulative_normalized_loss >= params.integration_risk_threshold:
      effects.policy_change_count += 1
      outcome.policy_change = True
      effects.enforce_boost = min(0.25, params.integration_policy_boost)
      effects.compliance_boost = min(
        0.20,
        params.integration_compliance_boost * (1.0 - effects.alert_fatigue),
      )
      effects.boost_remaining_events = params.boost_duration_events
    elif outcome.false_positive:
      effects.unnecessary_policy_change_count += 1
      effects.policy_change_count += 1
      outcome.policy_change = True
      effects.enforce_boost = min(0.25, params.integration_policy_boost)
      effects.boost_remaining_events = params.boost_duration_events
      effects.benign_action_block_count += 1
      effects.alert_fatigue = min(1.0, effects.alert_fatigue + params.alert_fatigue_increment)

  # Cross-member education: same pipeline as local, weaker eta, relevance filter
  if mech.education_cross and config.education_enabled and params.integration_education_trigger:
    if outcome.compromise or outcome.exposure or (outcome.detected and not outcome.compromise):
      any_completed = False
      for i, m in enumerate(members):
        if i == target_idx:
          continue  # local education already handled for target
        stages = edu_mgr.process_prompt(
          member=m,
          kind=outcome.kind,
          is_target=False,
          seed=seed,
          event_id=outcome.event_id,
          eta_scale=params.cross_member_eta_scale,
        )
        if stages["completed"]:
          any_completed = True
      if any_completed:
        outcome.education_intervention = True

  return outcome


def assert_m7_m8_parameter_parity(params_m7, params_m8: SimulationParams) -> None:
  if params_m7 != params_m8:
    raise AssertionError("M7 and M8 SimulationParams must be identical")


def assert_education_efficacy_parity(params: SimulationParams) -> None:
  """M8 must not receive a direct education-effectiveness bonus over M7 locals."""
  assert 0 < params.eta_edu <= 1.0
  assert 0 < params.cross_member_eta_scale <= 1.0
  # Cross-member efficacy must not exceed local
  assert params.cross_member_eta_scale <= 1.0 + 1e-12
