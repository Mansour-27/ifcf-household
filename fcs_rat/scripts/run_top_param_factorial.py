#!/usr/bin/env python3
"""2^5 factorial with paired bootstrap CI classification (benefit/harm/inconclusive)."""

from __future__ import annotations

import csv
import itertools
import random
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

# Display name: threat potency (code field remains attack_intensity)
FACTORS = {
  "p_enforce": (0.55, 0.90),
  "integration_policy_boost": (0.02, 0.20),
  "boost_duration_events": (3, 14),
  "p_fp": (0.03, 0.15),
  "attack_intensity": (0.7, 1.3),  # threat-potency / severity-success scale
}
N_PANEL = 40
SEED_BASE = 8800
BOOT_SEED = 20260717
B = 2000
OUT_CSV = ROOT / "results" / "top_param_factorial.csv"
OUT_TEX = ROOT / "results" / "generated_factorial_table.tex"
OUT_SUPP = ROOT / "results" / "generated_factorial_cells.tex"
OUT_MD = ROOT / "docs" / "TOP_PARAM_DECISION_MAP.md"


def boot_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def classify(lo: float, hi: float) -> str:
  if lo > 0:
    return "benefit"
  if hi < 0:
    return "harm"
  return "inconclusive"


def main() -> None:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  names = list(FACTORS.keys())
  lows = [FACTORS[n][0] for n in names]
  highs = [FACTORS[n][1] for n in names]

  traces = [
    generate_trace(SEED_BASE + i, "P1", "combined", 120, 168.0, len(profile.members))
    for i in range(N_PANEL)
  ]

  rows = []
  for levels in itertools.product([0, 1], repeat=5):
    kwargs = {}
    for n, lv, lo, hi in zip(names, levels, lows, highs):
      v = hi if lv else lo
      kwargs[n] = int(round(v)) if n == "boost_duration_events" else float(v)
    params = replace(SimulationParams(), **kwargs)
    sim = HouseholdSimulator(params)
    diffs = []
    for k, trace in enumerate(traces):
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      diffs.append(r7.residual_loss - r8.residual_loss)
    mean_d, clo, chi = boot_ci(diffs)
    region = classify(clo, chi)
    row = {n: kwargs[n] for n in names}
    row.update({
      "level_code": "".join(str(x) for x in levels),
      "mean_delta": round(mean_d, 6),
      "diff_boot_ci95_lo": round(clo, 6),
      "diff_boot_ci95_hi": round(chi, 6),
      "sign_region": region,  # CI-based
      "N_panel": N_PANEL,
    })
    rows.append(row)
    print(row["level_code"], region, f"{mean_d:+.4f}", f"[{clo:+.4f},{chi:+.4f}]")

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  benefit = sum(1 for r in rows if r["sign_region"] == "benefit")
  harm = sum(1 for r in rows if r["sign_region"] == "harm")
  incon = sum(1 for r in rows if r["sign_region"] == "inconclusive")

  lines = [
    r"% Factorial decision summary (CI-based classification)",
    r"\begin{tabular}{@{}lccc@{}}",
    r"\toprule",
    r"Region (95\% CI) & Count/32 & Mean $|\Delta|$ & Rule \\",
    r"\midrule",
    f"Benefit & {benefit} & "
    f"{statistics.mean(abs(r['mean_delta']) for r in rows if r['sign_region']=='benefit') if benefit else 0:.4f} & "
    r"CI entirely $>0$ \\",
    f"Inconclusive & {incon} & "
    f"{statistics.mean(abs(r['mean_delta']) for r in rows if r['sign_region']=='inconclusive') if incon else 0:.4f} & "
    r"CI includes 0 \\",
    f"Harm & {harm} & "
    f"{statistics.mean(abs(r['mean_delta']) for r in rows if r['sign_region']=='harm') if harm else 0:.4f} & "
    r"CI entirely $<0$ \\",
    r"\bottomrule",
    r"\end{tabular}",
  ]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

  # Full 32-cell table for supplement
  cell = [
    r"% All factorial cells",
    r"\begin{tabular}{@{}lcccccrrrl@{}}",
    r"\toprule",
    r"Code & $p_{\mathrm{enf}}$ & boost & dur & $p_{\mathrm{fp}}$ & potency & $\Delta$ & CI lo & CI hi & Class \\",
    r"\midrule",
  ]
  for r in rows:
    cell.append(
      f"{r['level_code']} & {r['p_enforce']:.2f} & {r['integration_policy_boost']:.2f} & "
      f"{r['boost_duration_events']} & {r['p_fp']:.2f} & {r['attack_intensity']:.1f} & "
      f"{r['mean_delta']:+.4f} & {r['diff_boot_ci95_lo']:+.4f} & {r['diff_boot_ci95_hi']:+.4f} & "
      f"{r['sign_region']} \\\\"
    )
  cell += [r"\bottomrule", r"\end{tabular}"]
  OUT_SUPP.write_text("\n".join(cell) + "\n", encoding="utf-8")

  md = [
    "# Top-parameter decision map (2^5 factorial, CI-based)",
    "",
    f"Factors (low/high): {FACTORS}",
    "Note: `attack_intensity` = threat-potency / severity-success scale (not arrival rate).",
    f"Panel N={N_PANEL}, seed_base={SEED_BASE}. Classification by paired bootstrap CI.",
    "",
    f"Regions: benefit={benefit}, inconclusive={incon}, harm={harm}.",
    "",
  ]
  OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
  print(f"Wrote {OUT_CSV}, {OUT_TEX}, {OUT_SUPP}")
  print(f"benefit={benefit} inconclusive={incon} harm={harm}")


if __name__ == "__main__":
  main()
