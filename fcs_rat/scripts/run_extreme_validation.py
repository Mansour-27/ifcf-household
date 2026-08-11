#!/usr/bin/env python3
"""Extreme-condition validation probes (deterministic paired M7/M8)."""

from __future__ import annotations

import csv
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

OUT_CSV = ROOT / "results" / "extreme_condition_validation.csv"
OUT_TEX = ROOT / "results" / "generated_extreme_table.tex"
OUT_MD = ROOT / "docs" / "EXTREME_CONDITION_VALIDATION.md"
SEED = 42
N_EVENTS = 120


def run(params: SimulationParams, label: str) -> dict:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  trace = generate_trace(SEED, "P1", "combined", N_EVENTS, params.horizon_time_units, len(profile.members))
  sim = HouseholdSimulator(params)
  r7 = sim.run_replication(0, CONFIGURATIONS["M7"], profile, trace)
  r8 = sim.run_replication(0, CONFIGURATIONS["M8"], profile, trace)
  return {
    "condition": label,
    "M7_sec_nrl": r7.security_nrl,
    "M8_sec_nrl": r8.security_nrl,
    "M7_priv_nrl": r7.privacy_nrl,
    "M8_priv_nrl": r8.privacy_nrl,
    "M7_combined": r7.residual_loss,
    "M8_combined": r8.residual_loss,
    "M7_compromises": r7.compromise_count,
    "M8_compromises": r8.compromise_count,
    "M7_exposures": r7.privacy_exposure_count,
    "M8_exposures": r8.privacy_exposure_count,
    "delta_combined": r7.residual_loss - r8.residual_loss,
    "expected": "",
  }


def main() -> None:
  base = SimulationParams()
  cases = [
    (replace(base), "baseline", "reference behaviour"),
    (replace(base, p_det=0.0), "p_det=0", "security detection off ⇒ more compromises"),
    (replace(base, p_det=1.0), "p_det=1", "perfect detection ⇒ fewer compromises"),
    (replace(base, p_enforce=0.0), "p_enforce=0", "no privacy enforcement ⇒ more exposures"),
    (replace(base, p_enforce=1.0), "p_enforce=1", "max enforcement ⇒ fewer exposures"),
    (replace(base, p_complete_base=0.0, p_accept_base=0.0), "no_education_completion", "L stays near 0"),
    (replace(base, p_fp=0.0), "p_fp=0", "no false-positive alerts"),
    (replace(base, cooldown_events=1), "cooldown=1", "dense education offers"),
    (replace(base, cooldown_events=100), "cooldown=100", "rare education offers"),
    (replace(base, attack_intensity=0.0), "no_threats", "near-zero potential/realized"),
    (replace(base, attack_intensity=1.4), "max_attack_intensity", "higher severity/q"),
  ]

  rows = []
  for params, label, expected in cases:
    r = run(params, label)
    r["expected"] = expected
    rows.append(r)
    print(label, f"Δ={r['delta_combined']:+.4f}", f"comp={r['M7_compromises']}/{r['M8_compromises']}")

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  lines = [
    r"% Extreme-condition validation (seed=42, one paired trace)",
    r"\begin{tabular}{@{}lcccc@{}}",
    r"\toprule",
    r"Condition & M7 comb. & M8 comb. & $\Delta$ & Compromises M7/M8 \\",
    r"\midrule",
  ]
  for r in rows:
    cond = r["condition"].replace("_", r"\_")
    lines.append(
      f"{cond} & {r['M7_combined']:.3f} & {r['M8_combined']:.3f} & "
      f"{r['delta_combined']:+.3f} & {r['M7_compromises']}/{r['M8_compromises']} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

  md = ["# Extreme-condition validation", "",
        "Single paired trace (seed=42, P1, 120 events). Qualitative directional checks.", ""]
  for r in rows:
    md.append(f"- **{r['condition']}**: Δ={r['delta_combined']:+.4f}; expected: {r['expected']}")
  OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
  print(f"Wrote {OUT_CSV}, {OUT_TEX}, {OUT_MD}")


if __name__ == "__main__":
  main()
