#!/usr/bin/env python3
"""Convergence pilot for paired M7-M8 NRL difference.

Prespecified precision target (before final analysis):
  paired-difference 95% CI half-width <= 0.001
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

PRECISION_TARGET = 0.001


def ci_half_width(values: list[float], z: float = 1.96) -> float:
  n = len(values)
  if n < 2:
    return float("nan")
  mean = sum(values) / n
  var = sum((x - mean) ** 2 for x in values) / (n - 1)
  return z * math.sqrt(var / n)


def main() -> None:
  params = SimulationParams()
  sim = HouseholdSimulator(params)
  profiles = load_household_profiles(ROOT / "config" / "household_profiles.json")
  profile = profiles["P1"]
  out = ROOT / "results" / "convergence_M7_M8.csv"
  out.parent.mkdir(parents=True, exist_ok=True)

  rows = []
  selected_n = None
  for n in [20, 50, 100, 200, 500]:
    diffs = []
    for k in range(n):
      seed = 1000 + k
      trace = generate_trace(
        seed, "P1", "combined",
        params.events_per_replication,
        params.horizon_time_units,
        len(profile.members),
      )
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      diffs.append(r7.residual_loss - r8.residual_loss)
    hw = ci_half_width(diffs)
    meets = hw <= PRECISION_TARGET
    if meets and selected_n is None:
      selected_n = n
    rows.append({
      "N": n,
      "mean_M7_minus_M8": sum(diffs) / len(diffs),
      "ci_half_width": hw,
      "meets_target_0p001": meets,
    })

  with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  just = ROOT / "docs" / "replication_justification.md"
  just.write_text(
    "# Replication count justification\n\n"
    f"**Prespecified precision target:** paired-difference 95% CI half-width "
    f"$\\le {PRECISION_TARGET}$ (chosen because the expected effect is O(0.002)).\n\n"
    "Primary experiment uses a fixed **120-event household stress-test trace** "
    "(event-indexed; not a representative calendar week).\n\n"
    "| N | Mean (M7−M8) | 95% CI half-width | Meets ≤0.001 |\n"
    "|---|--------------|-------------------|--------------|\n"
    + "\n".join(
      f"| {r['N']} | {r['mean_M7_minus_M8']:.6f} | {r['ci_half_width']:.6f} | "
      f"{'yes' if r['meets_target_0p001'] else 'no'} |"
      for r in rows
    )
    + f"\n\n**Selected N = {selected_n}**.\n",
    encoding="utf-8",
  )
  print(f"Wrote {out}; selected N={selected_n}")
  for r in rows:
    print(r)


if __name__ == "__main__":
  main()
