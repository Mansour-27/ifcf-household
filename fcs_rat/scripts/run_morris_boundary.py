#!/usr/bin/env python3
"""N=500 boundary confirmation for top Morris-sensitive regions."""

from __future__ import annotations

import csv
import statistics
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

N = 500
SEED_BASE = 30000

CASES = [
  ("baseline", {}),
  ("high_policy_boost", {"integration_policy_boost": 0.25, "boost_duration_events": 16}),
  ("low_policy_boost", {"integration_policy_boost": 0.0, "boost_duration_events": 2}),
  ("weak_privacy_enforce", {"p_enforce": 0.50}),
  ("strong_privacy_enforce", {"p_enforce": 0.95}),
  ("high_fp", {"p_fp": 0.20}),
  ("high_attack", {"attack_intensity": 1.4}),
  ("edu_high_complete_eta", {"p_complete_base": 0.85, "eta_edu": 0.45, "cross_member_relevance": 1.0, "cooldown_events": 3}),
]


def main() -> None:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  rows = []
  for name, overrides in CASES:
    params = replace(SimulationParams(), **overrides)
    sim = HouseholdSimulator(params)
    diffs = []
    pos = null = neg = 0
    for k in range(N):
      seed = SEED_BASE + k
      trace = generate_trace(
        seed, "P1", "combined",
        params.events_per_replication, params.horizon_time_units, len(profile.members),
      )
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      d = r7.residual_loss - r8.residual_loss
      diffs.append(d)
      if abs(d) < 1e-12:
        null += 1
      elif d > 0:
        pos += 1
      else:
        neg += 1
    dm = statistics.mean(diffs)
    rows.append({
      "case": name,
      "mean_diff": round(dm, 6),
      "positive": pos,
      "null": null,
      "negative": neg,
      **{k: overrides.get(k, "") for k in (
        "integration_policy_boost", "boost_duration_events", "p_enforce",
        "p_fp", "attack_intensity", "p_complete_base", "eta_edu",
        "cross_member_relevance", "cooldown_events",
      )},
    })
    print(f"{name}: Δ={dm:.4f} +{pos}/0{null}/-{neg}")

  out = ROOT / "results" / "morris_boundary_N500.csv"
  with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
  print(f"Wrote {out}")


if __name__ == "__main__":
  main()
