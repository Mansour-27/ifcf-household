"""Simulation configuration and M0--M8 ablation definitions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class ComponentFlags:
  security_enabled: bool
  privacy_enabled: bool
  education_enabled: bool
  integration_enabled: bool

  def as_tuple(self) -> Tuple[int, int, int, int]:
    return (
      int(self.security_enabled),
      int(self.privacy_enabled),
      int(self.education_enabled),
      int(self.integration_enabled),
    )


@dataclass
class AblationConfig:
  """Named ablation configuration (M0--M8)."""

  name: str
  flags: ComponentFlags

  @property
  def security_enabled(self) -> bool:
    return self.flags.security_enabled

  @property
  def privacy_enabled(self) -> bool:
    return self.flags.privacy_enabled

  @property
  def education_enabled(self) -> bool:
    return self.flags.education_enabled

  @property
  def integration_enabled(self) -> bool:
    return self.flags.integration_enabled


@dataclass
class SimulationParams:
  """Component-level parameters shared by M7 and M8 (integration uses separate rules)."""

  # Threat intensity (scales exogenous event q_base / severity)
  attack_intensity: float = 1.0

  # Baseline behavioral scales (applied to profile c0 / q0 at clone time)
  baseline_compliance_scale: float = 1.0
  baseline_susceptibility_scale: float = 1.0

  # Detector (security component)
  p_det: float = 0.82
  p_auto_block: float = 0.75
  p_fp: float = 0.08

  # Privacy component
  p_enforce: float = 0.80
  enforcement_success: float = 0.85

  # Education component (staged pipeline)
  eta_edu: float = 0.25
  delta_decay: float = 0.02
  kappa_c: float = 0.30
  kappa_q: float = 0.40
  p_accept_base: float = 0.85
  p_complete_base: float = 0.55
  cooldown_events: int = 8
  max_prompts_per_member: int = 12
  max_edu_queue: int = 2
  education_fatigue_coef: float = 0.08
  # Completion fatigue functional form: linear | saturating | exponential
  # All forms equal p_complete_base at zero fatigue and zero queue.
  completion_fatigue_form: str = "linear"
  cross_member_relevance: float = 0.70
  cross_member_eta_scale: float = 0.35

  # Integration layer (M8 only)
  integration_risk_threshold: float = 0.55
  integration_policy_boost: float = 0.10
  integration_compliance_boost: float = 0.08
  integration_education_trigger: bool = True
  boost_duration_events: int = 8

  # Integration costs
  alert_fatigue_threshold: int = 5
  alert_fatigue_increment: float = 0.08

  # Loss combination — reference equal weights (not universally correct)
  security_loss_weight: float = 0.5
  privacy_loss_weight: float = 0.5

  # Simulation horizon: event-indexed stress test (not a calendar week)
  horizon_time_units: float = 168.0
  events_per_replication: int = 120

  def validate(self) -> None:
    for name, val in [
      ("p_det", self.p_det),
      ("p_auto_block", self.p_auto_block),
      ("p_fp", self.p_fp),
      ("p_enforce", self.p_enforce),
      ("enforcement_success", self.enforcement_success),
      ("eta_edu", self.eta_edu),
      ("delta_decay", self.delta_decay),
      ("kappa_c", self.kappa_c),
      ("kappa_q", self.kappa_q),
    ]:
      if not 0.0 <= val <= 1.0:
        raise ValueError(f"{name} must be in [0,1], got {val}")
    w_sum = self.security_loss_weight + self.privacy_loss_weight
    if abs(w_sum - 1.0) > 1e-9:
      raise ValueError(f"loss weights must sum to 1, got {w_sum}")


CONFIGURATIONS: Dict[str, AblationConfig] = {
  "M0": AblationConfig("M0", ComponentFlags(False, False, False, False)),
  "M1": AblationConfig("M1", ComponentFlags(True, False, False, False)),
  "M2": AblationConfig("M2", ComponentFlags(False, True, False, False)),
  "M3": AblationConfig("M3", ComponentFlags(False, False, True, False)),
  "M4": AblationConfig("M4", ComponentFlags(True, True, False, False)),
  "M5": AblationConfig("M5", ComponentFlags(True, False, True, False)),
  "M6": AblationConfig("M6", ComponentFlags(False, True, True, False)),
  "M7": AblationConfig("M7", ComponentFlags(True, True, True, False)),
  "M8": AblationConfig("M8", ComponentFlags(True, True, True, True)),
}
