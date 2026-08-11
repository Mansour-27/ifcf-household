"""Education pipeline: trigger → offer → accept → complete → learning update.

A triggered/offered prompt does NOT automatically improve learning state L.
L updates only after simulated module completion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .household import MemberState
from .rng_streams import bernoulli, uniform


def clip01(x: float) -> float:
  return max(0.0, min(1.0, x))


# Incident kind → education topic
TOPIC_MAP = {
  "phishing": "phishing_awareness",
  "malware": "malware_hygiene",
  "privacy": "privacy_settings",
}


def topic_for_kind(kind: str) -> Optional[str]:
  return TOPIC_MAP.get(kind)


def is_relevant(member: MemberState, kind: str, is_target: bool, relevance_p: float, seed: int, event_id: str, mid: str) -> bool:
  """Explicit relevance rule for who may receive a prompt."""
  if is_target:
    return True  # directly affected member always relevant for local education
  # Cross-member: parents always relevant for child incidents; others with probability
  if member.role in ("parent", "older_adult"):
    return True
  if member.role == "teen" and kind in ("phishing", "malware", "privacy"):
    return bernoulli(seed, f"{event_id}:{mid}", "relevance", relevance_p)
  if member.role == "child":
    # Children receive cross-member prompts only for phishing/malware with reduced relevance
    if kind in ("phishing", "malware"):
      return bernoulli(seed, f"{event_id}:{mid}", "relevance", relevance_p * 0.5)
    return False
  return bernoulli(seed, f"{event_id}:{mid}", "relevance", relevance_p)


@dataclass
class EducationParams:
  eta_edu: float = 0.25
  delta_decay: float = 0.02
  kappa_c: float = 0.30
  kappa_q: float = 0.40
  p_accept_base: float = 0.85
  p_complete_base: float = 0.55
  cooldown_events: int = 8
  max_prompts_per_member: int = 12
  max_queue: int = 2
  education_fatigue_coef: float = 0.08
  completion_fatigue_form: str = "linear"  # linear | saturating | exponential
  cross_member_relevance: float = 0.70
  cross_member_eta_scale: float = 0.35  # weaker learning for cross-member modules


@dataclass
class EducationCounters:
  education_triggered_count: int = 0
  education_offered_count: int = 0
  education_accepted_count: int = 0
  education_completed_count: int = 0
  education_ignored_count: int = 0
  education_duplicate_suppressed_count: int = 0
  education_queue_full_suppressed_count: int = 0
  prompts_per_member: Dict[str, int] = field(default_factory=dict)

  @property
  def completion_burden(self) -> float:
    """Completed modules relative to offers (queue pressure proxy)."""
    if self.education_offered_count <= 0:
      return 0.0
    return self.education_completed_count / max(1, self.education_offered_count)


@dataclass
class EducationManager:
  """Manages per-member cooldowns, queues, and staged education outcomes."""

  params: EducationParams
  counters: EducationCounters = field(default_factory=EducationCounters)
  # member_id -> topic -> last event index when offered
  last_offer_event_idx: Dict[str, Dict[str, int]] = field(default_factory=dict)
  # member_id -> open queue length
  queue_len: Dict[str, int] = field(default_factory=dict)
  # member_id -> prompt fatigue (0-1)
  prompt_fatigue: Dict[str, float] = field(default_factory=dict)
  event_index: int = 0

  def decay_members(self, members: List[MemberState], delta_t: float) -> None:
    for m in members:
      m.L = clip01(m.L * math.exp(-self.params.delta_decay * delta_t))

  def compliance(self, member: MemberState) -> float:
    return clip01(member.c0 + self.params.kappa_c * member.L)

  def susceptibility(self, member: MemberState) -> float:
    return clip01(member.q0 * (1.0 - self.params.kappa_q * member.L))

  def _can_offer(self, member_id: str, topic: str) -> Tuple[bool, str]:
    prompts = self.counters.prompts_per_member.get(member_id, 0)
    if prompts >= self.params.max_prompts_per_member:
      return False, "max_prompts"
    q = self.queue_len.get(member_id, 0)
    if q >= self.params.max_queue:
      return False, "queue_full"
    last = self.last_offer_event_idx.get(member_id, {}).get(topic, -10**9)
    if self.event_index - last < self.params.cooldown_events:
      return False, "cooldown"
    return True, "ok"

  def _p_complete(self, member: MemberState, relevance_bonus: float = 0.0) -> float:
    """Completion probability under selected fatigue functional form.

    All forms equal ``p_complete_base + relevance_bonus`` (clipped) at F=0, Q=0.
    """
    fat = self.prompt_fatigue.get(member.member_id, 0.0)
    q = self.queue_len.get(member.member_id, 0)
    beta_f = self.params.education_fatigue_coef
    beta_q = 0.05
    p0 = self.params.p_complete_base
    form = getattr(self.params, "completion_fatigue_form", "linear") or "linear"
    if form == "saturating":
      return clip01(p0 / (1.0 + beta_f * fat + beta_q * q) + relevance_bonus)
    if form == "exponential":
      return clip01(p0 * math.exp(-beta_f * fat - beta_q * q) + relevance_bonus)
    # linear (default)
    return clip01(p0 - beta_f * fat - beta_q * q + relevance_bonus)

  def process_prompt(
    self,
    member: MemberState,
    kind: str,
    is_target: bool,
    seed: int,
    event_id: str,
    eta_scale: float = 1.0,
  ) -> Dict[str, bool]:
    """Run trigger→offer→accept→complete pipeline for one member.

    Returns stage flags. Learning applied only on completion.
    """
    result = {
      "triggered": False,
      "offered": False,
      "accepted": False,
      "completed": False,
      "ignored": False,
      "suppressed": False,
      "learning_applied": False,
    }
    topic = topic_for_kind(kind)
    if topic is None:
      return result

    result["triggered"] = True
    self.counters.education_triggered_count += 1

    if not is_relevant(
      member, kind, is_target,
      self.params.cross_member_relevance, seed, event_id, member.member_id,
    ):
      result["ignored"] = True
      self.counters.education_ignored_count += 1
      return result

    ok, reason = self._can_offer(member.member_id, topic)
    if not ok:
      result["suppressed"] = True
      self.counters.education_duplicate_suppressed_count += 1
      if reason == "queue_full":
        self.counters.education_queue_full_suppressed_count += 1
      return result

    # Offer
    result["offered"] = True
    self.counters.education_offered_count += 1
    self.counters.prompts_per_member[member.member_id] = (
      self.counters.prompts_per_member.get(member.member_id, 0) + 1
    )
    self.last_offer_event_idx.setdefault(member.member_id, {})[topic] = self.event_index
    self.queue_len[member.member_id] = self.queue_len.get(member.member_id, 0) + 1

    # Accept
    if not bernoulli(seed, f"{event_id}:{member.member_id}", "edu_accept", self.params.p_accept_base):
      result["ignored"] = True
      self.counters.education_ignored_count += 1
      self.queue_len[member.member_id] = max(0, self.queue_len[member.member_id] - 1)
      self.prompt_fatigue[member.member_id] = clip01(
        self.prompt_fatigue.get(member.member_id, 0.0) + 0.05
      )
      return result

    result["accepted"] = True
    self.counters.education_accepted_count += 1

    # Complete
    p_comp = self._p_complete(member, relevance_bonus=0.05 if is_target else 0.0)
    if not bernoulli(seed, f"{event_id}:{member.member_id}", "edu_complete", p_comp):
      result["ignored"] = True
      self.counters.education_ignored_count += 1
      self.queue_len[member.member_id] = max(0, self.queue_len[member.member_id] - 1)
      self.prompt_fatigue[member.member_id] = clip01(
        self.prompt_fatigue.get(member.member_id, 0.0) + 0.10
      )
      return result

    result["completed"] = True
    self.counters.education_completed_count += 1
    self.queue_len[member.member_id] = max(0, self.queue_len[member.member_id] - 1)

    # Learning update ONLY on completion
    eta = self.params.eta_edu * eta_scale
    member.L = clip01(member.L + eta * (1.0 - member.L))
    result["learning_applied"] = True
    # Completing reduces fatigue slightly
    self.prompt_fatigue[member.member_id] = clip01(
      self.prompt_fatigue.get(member.member_id, 0.0) - 0.03
    )
    return result


# Backward-compatible thin wrapper used by older tests
@dataclass
class EducationState:
  eta_edu: float
  delta_decay: float
  kappa_c: float
  kappa_q: float

  def apply_intervention(self, member: MemberState) -> None:
    member.L = clip01(member.L + self.eta_edu * (1.0 - member.L))

  def decay(self, member: MemberState, delta_t: float) -> None:
    member.L = clip01(member.L * math.exp(-self.delta_decay * delta_t))

  def compliance(self, member: MemberState) -> float:
    return clip01(member.c0 + self.kappa_c * member.L)

  def susceptibility(self, member: MemberState) -> float:
    return clip01(member.q0 * (1.0 - self.kappa_q * member.L))
