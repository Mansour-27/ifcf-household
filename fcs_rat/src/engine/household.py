"""Household profiles with normalized member weights."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List


@dataclass
class MemberState:
  member_id: str
  role: str
  age: int
  tech_savviness: float  # 0--10 scale
  weight: float = 0.0
  c0: float = 0.0  # baseline compliance
  q0: float = 0.0  # baseline susceptibility (attack success if no response)
  q0_ref: float = 0.0  # unscaled profile susceptibility used as relative reference
  L: float = 0.0  # learning state in [0,1]
  devices: List[str] = field(default_factory=list)


@dataclass
class HouseholdProfile:
  profile_id: str
  name: str
  members: List[MemberState]
  device_count: int

  def normalize_weights(self) -> None:
    raw: List[float] = []
    for m in self.members:
      if m.role == "parent":
        raw.append(1.0)
      elif m.role == "teen":
        raw.append(0.85)
      elif m.role == "child":
        raw.append(0.75)
      elif m.role == "older_adult":
        raw.append(0.90)
      else:
        raw.append(0.80)
    total = sum(raw)
    if total <= 0:
      raise ValueError("invalid household: zero weight sum")
    for m, w in zip(self.members, raw):
      m.weight = w / total

  def member_by_index(self, idx: int) -> MemberState:
    return self.members[idx % len(self.members)]


def _baseline_compliance_q(member: MemberState, tech_factor: float) -> None:
  """Map profile attributes to baseline compliance and susceptibility."""
  tech = member.tech_savviness / 10.0
  age = member.age
  member.c0 = max(0.05, min(0.95, 0.35 + 0.45 * tech * tech_factor))
  base_q = 0.55
  if age < 14:
    base_q += 0.15
  elif age < 18:
    base_q += 0.08
  member.q0 = max(0.05, min(0.95, base_q - 0.25 * tech * tech_factor))
  member.q0_ref = member.q0


def load_household_profiles(path: str | Path) -> Dict[str, HouseholdProfile]:
  data = json.loads(Path(path).read_text(encoding="utf-8"))
  profiles: Dict[str, HouseholdProfile] = {}
  for p in data["profiles"]:
    members = []
    for m in p["members"]:
      ms = MemberState(
        member_id=m["member_id"],
        role=m["role"],
        age=m["age"],
        tech_savviness=float(m["tech_savviness"]),
        devices=list(m.get("devices", [])),
      )
      _baseline_compliance_q(ms, float(p.get("tech_factor", 1.0)))
      members.append(ms)
    profile = HouseholdProfile(
      profile_id=p["profile_id"],
      name=p["name"],
      members=members,
      device_count=int(p.get("device_count", len(members) * 2)),
    )
    profile.normalize_weights()
    profiles[profile.profile_id] = profile
  return profiles
