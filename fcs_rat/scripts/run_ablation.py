#!/usr/bin/env python3
"""Run M0--M8 ablation with paired exogenous threat traces."""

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
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace


def run_ablation(
  n_replications: int,
  profile_id: str,
  scenario: str,
  seed_base: int,
  output_csv: Path,
  configs: list[str] | None = None,
) -> None:
  params = SimulationParams()
  sim = HouseholdSimulator(params)
  profiles = load_household_profiles(ROOT / "config" / "household_profiles.json")
  profile = profiles[profile_id]
  config_names = configs or list(CONFIGURATIONS.keys())

  output_csv.parent.mkdir(parents=True, exist_ok=True)
  fieldnames = list(sim.run_replication(0, CONFIGURATIONS["M0"], profile, generate_trace(
    seed_base, profile_id, scenario, params.events_per_replication, params.horizon_time_units, len(profile.members)
  )).to_csv_row().keys())

  rows = []
  for k in range(n_replications):
    seed = seed_base + k
    trace = generate_trace(
      seed,
      profile_id,
      scenario,
      params.events_per_replication,
      params.horizon_time_units,
      len(profile.members),
    )
    for cname in config_names:
      result = sim.run_replication(k, CONFIGURATIONS[cname], profile, trace)
      rows.append(result.to_csv_row())

  with output_csv.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

  meta = {
    "n_replications": n_replications,
    "profile_id": profile_id,
    "scenario": scenario,
    "seed_base": seed_base,
    "configs": config_names,
    "params": params.__dict__,
  }
  output_csv.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
  print(f"Wrote {len(rows)} rows to {output_csv}")


def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--replications", type=int, default=100)
  parser.add_argument("--profile", default="P1")
  parser.add_argument("--scenario", default="combined")
  parser.add_argument("--seed-base", type=int, default=42)
  parser.add_argument("--output", default="results/raw/ablation_replications.csv")
  parser.add_argument("--configs", nargs="*", default=None)
  args = parser.parse_args()
  run_ablation(
    args.replications,
    args.profile,
    args.scenario,
    args.seed_base,
    ROOT / args.output,
    args.configs,
  )


if __name__ == "__main__":
  main()
