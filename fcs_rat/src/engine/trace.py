"""Exogenous threat trace generation (configuration-independent)."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Literal

from .rng_streams import rng_for, uniform

EventKind = Literal["phishing", "malware", "privacy", "benign"]


@dataclass(frozen=True)
class TraceEvent:
  event_id: str
  timestamp: float
  kind: EventKind
  target_member_idx: int
  severity: float  # 0--1 normalized impact scale
  q_base: float  # conditional success / exposure if no effective response

  def to_dict(self) -> Dict[str, Any]:
    return asdict(self)


@dataclass
class ExogenousTrace:
  seed: int
  profile_id: str
  scenario: str
  events: List[TraceEvent]

  def to_dict(self) -> Dict[str, Any]:
    return {
      "seed": self.seed,
      "profile_id": self.profile_id,
      "scenario": self.scenario,
      "events": [e.to_dict() for e in self.events],
    }


def generate_trace(
  seed: int,
  profile_id: str,
  scenario: str,
  n_events: int,
  horizon: float,
  n_members: int,
) -> ExogenousTrace:
  """Generate exogenous event stream independent of ablation configuration."""
  events: List[TraceEvent] = []
  kind_weights = {
    "combined": [("phishing", 0.36), ("malware", 0.18), ("privacy", 0.26), ("benign", 0.20)],
    "phishing": [("phishing", 0.70), ("benign", 0.30)],
    "malware": [("malware", 0.65), ("benign", 0.35)],
    "privacy": [("privacy", 0.70), ("benign", 0.30)],
  }
  weights = kind_weights.get(scenario, kind_weights["combined"])

  for i in range(n_events):
    eid = f"E{i:05d}"
    ts_rng = rng_for(seed, eid, "timestamp")
    timestamp = ts_rng.uniform(0, horizon)

    kind_rng = rng_for(seed, eid, "kind")
    r = kind_rng.random()
    cumulative = 0.0
    kind: EventKind = "benign"
    for k, w in weights:
      cumulative += w
      if r <= cumulative:
        kind = k  # type: ignore
        break

    target_idx = int(uniform(seed, eid, "target") * n_members) % n_members

    sev_rng = rng_for(seed, eid, "severity")
    if kind == "benign":
      severity = 0.0
      q_base = 0.0
    elif kind == "phishing":
      severity = 0.55 + 0.35 * sev_rng.random()
      q_base = 0.35 + 0.40 * uniform(seed, eid, "q_base")
    elif kind == "malware":
      severity = 0.65 + 0.30 * sev_rng.random()
      q_base = 0.30 + 0.45 * uniform(seed, eid, "q_base")
    else:  # privacy
      severity = 0.50 + 0.40 * sev_rng.random()
      q_base = 0.28 + 0.42 * uniform(seed, eid, "q_base")

    events.append(
      TraceEvent(
        event_id=eid,
        timestamp=timestamp,
        kind=kind,
        target_member_idx=target_idx,
        severity=round(severity, 6),
        q_base=round(q_base, 6),
      )
    )

  events.sort(key=lambda e: e.timestamp)
  return ExogenousTrace(seed=seed, profile_id=profile_id, scenario=scenario, events=events)
