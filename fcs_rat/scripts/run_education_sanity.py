#!/usr/bin/env python3
"""Education-mechanism sanity factorial (pre-Morris gate)."""

from __future__ import annotations

import csv
import itertools
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

# Compact factorial levels
LEVELS = {
  "p_complete_base": [0.25, 0.55, 0.85],
  "eta_edu": [0.10, 0.25, 0.40],
  "cooldown_events": [3, 8, 15],
  "cross_member_relevance": [0.30, 0.70, 1.00],
  "education_fatigue_coef": [0.0, 0.08, 0.20],
}

N_TRACES = 40  # paired traces per grid point (sanity, not final N)
SEED_BASE = 7000


def main() -> None:
  profiles = load_household_profiles(ROOT / "config" / "household_profiles.json")
  profile = profiles["P1"]
  keys = list(LEVELS.keys())
  combos = list(itertools.product(*[LEVELS[k] for k in keys]))
  # Full 3^5=243 is heavy with 40 traces × 2 configs; subsample to 3^3×baseline axes
  # Use one-factor-at-a-time + full baseline corners: keep all combos but N_TRACES=20
  n_traces = 20
  out = ROOT / "results" / "education_sanity_grid.csv"
  out.parent.mkdir(parents=True, exist_ok=True)
  rows = []

  for combo in combos:
    settings = dict(zip(keys, combo))
    params = SimulationParams(**{**SimulationParams().__dict__, **settings})
    sim = HouseholdSimulator(params)
    diffs = []
    for k in range(n_traces):
      seed = SEED_BASE + k
      trace = generate_trace(
        seed, "P1", "combined",
        params.events_per_replication,
        params.horizon_time_units,
        len(profile.members),
      )
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      diffs.append(r7.residual_loss - r8.residual_loss)
      rows.append({
        **settings,
        "replication_id": k,
        "seed": seed,
        "M7_nrl": r7.residual_loss,
        "M8_nrl": r8.residual_loss,
        "paired_diff": r7.residual_loss - r8.residual_loss,
        "M7_offered": r7.education_offered_count,
        "M8_offered": r8.education_offered_count,
        "M7_completed": r7.education_completed_count,
        "M8_completed": r8.education_completed_count,
        "M7_final_L": r7.final_learning_state,
        "M8_final_L": r8.final_learning_state,
        "M7_alerts": r7.alert_count,
        "M8_alerts": r8.alert_count,
        "sign": (
          "positive" if r7.residual_loss - r8.residual_loss > 1e-12
          else ("negative" if r7.residual_loss - r8.residual_loss < -1e-12 else "null")
        ),
      })

  with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  # Summary by setting hash
  print(f"Wrote {len(rows)} rows ({len(combos)} combos × {n_traces}) to {out}")

  # Figure: benefit vs burden at baseline-ish points
  try:
    import matplotlib.pyplot as plt
  except ImportError:
    return
  # Aggregate per combo
  from collections import defaultdict
  agg = defaultdict(list)
  for r in rows:
    key = tuple(r[k] for k in keys)
    agg[key].append(r)
  xs, ys = [], []
  for key, rs in agg.items():
    mean_diff = statistics.mean(x["paired_diff"] for x in rs)
    mean_burden = statistics.mean(x["M8_offered"] for x in rs)
    xs.append(mean_burden)
    ys.append(mean_diff)
  fig, ax = plt.subplots(figsize=(7, 4))
  ax.scatter(xs, ys, alpha=0.6)
  ax.set_xlabel("Mean M8 education prompts offered")
  ax.set_ylabel("Mean paired NRL difference (M7−M8)")
  ax.set_title("Education sanity grid: benefit vs prompt burden")
  ax.axhline(0, color="gray", linestyle="--")
  fig.tight_layout()
  fig_path = ROOT / "figures" / "education_benefit_vs_burden.pdf"
  fig_path.parent.mkdir(parents=True, exist_ok=True)
  fig.savefig(fig_path)
  plt.close(fig)
  print(f"Wrote {fig_path}")


if __name__ == "__main__":
  main()
