#!/usr/bin/env python3
"""Integration-mechanism ablation I0--I7 (paired traces)."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.integration import MECHANISM_CONFIGS
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--replications", type=int, default=500)
  parser.add_argument("--profile", default="P1")
  parser.add_argument("--seed-base", type=int, default=42)
  parser.add_argument("--output", default="results/mechanism_ablation_N500.csv")
  args = parser.parse_args()

  params = SimulationParams()
  profiles = load_household_profiles(ROOT / "config" / "household_profiles.json")
  profile = profiles[args.profile]
  m8 = CONFIGURATIONS["M8"]
  m7 = CONFIGURATIONS["M7"]

  out = ROOT / args.output
  out.parent.mkdir(parents=True, exist_ok=True)
  rows = []

  for k in range(args.replications):
    seed = args.seed_base + k
    trace = generate_trace(
      seed, args.profile, "combined",
      params.events_per_replication,
      params.horizon_time_units,
      len(profile.members),
    )
    # I0 = M7
    r0 = HouseholdSimulator(params).run_replication(k, m7, profile, trace)
    row0 = r0.to_csv_row()
    row0["configuration"] = "I0"
    row0["mechanism"] = "none(=M7)"
    rows.append(row0)

    for iname, mech in MECHANISM_CONFIGS.items():
      if iname == "I0":
        continue
      sim = HouseholdSimulator(params, mechanisms=mech)
      # I1--I6 use M8 component flags with restricted mechanisms; I7 = full M8
      cfg = m8
      r = sim.run_replication(k, cfg, profile, trace)
      row = r.to_csv_row()
      row["configuration"] = iname
      row["mechanism"] = (
        f"broadcast={mech.broadcast},policy={mech.policy},"
        f"edu_cross={mech.education_cross}"
      )
      rows.append(row)

  fieldnames = list(rows[0].keys())
  with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(rows)

  meta = {
    "n_replications": args.replications,
    "profile": args.profile,
    "seed_base": args.seed_base,
    "note": "I0=M7; I7=full M8; I1-I6=M8 flags with mechanism subsets",
  }
  out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
  print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
  main()
