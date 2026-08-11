#!/usr/bin/env python3
"""Trace-length robustness: T in {30,60,120,240,480}, N=100 paired M7/M8."""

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

OUT_CSV = ROOT / "results" / "trace_length_sweep.csv"
OUT_TEX = ROOT / "results" / "generated_trace_length_table.tex"
N = 100
SEED_BASE = 4200
LENGTHS = [30, 60, 120, 240, 480]


def main() -> None:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  params = SimulationParams()
  sim = HouseholdSimulator(params)
  rows = []
  for T in LENGTHS:
    p = replace(params, events_per_replication=T)
    sim = HouseholdSimulator(p)
    diffs, sec_d, priv_d = [], [], []
    for k in range(N):
      seed = SEED_BASE + k
      trace = generate_trace(seed, "P1", "combined", T, p.horizon_time_units, len(profile.members))
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      diffs.append(r7.residual_loss - r8.residual_loss)
      sec_d.append(r7.security_nrl - r8.security_nrl)
      priv_d.append(r7.privacy_nrl - r8.privacy_nrl)
    rows.append({
      "T": T,
      "N": N,
      "mean_delta": round(statistics.mean(diffs), 6),
      "mean_sec_delta": round(statistics.mean(sec_d), 6),
      "mean_priv_delta": round(statistics.mean(priv_d), 6),
      "positive_pct": round(100.0 * sum(1 for d in diffs if d > 1e-12) / N, 1),
      "negative_pct": round(100.0 * sum(1 for d in diffs if d < -1e-12) / N, 1),
    })
    print(f"T={T}: Δ={rows[-1]['mean_delta']:+.4f} sec={rows[-1]['mean_sec_delta']:+.4f} priv={rows[-1]['mean_priv_delta']:+.4f}")

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  lines = [
    r"% Trace-length robustness",
    r"\begin{tabular}{@{}rcccc@{}}",
    r"\toprule",
    r"$T$ events & Mean $\Delta$ & Sec.\ $\Delta$ & Priv.\ $\Delta$ & $+\%$/$-\%$ \\",
    r"\midrule",
  ]
  for r in rows:
    mark = r"\textit{ref}" if r["T"] == 120 else ""
    lines.append(
      f"{r['T']}{(' '+mark) if mark else ''} & {r['mean_delta']:+.4f} & "
      f"{r['mean_sec_delta']:+.4f} & {r['mean_priv_delta']:+.4f} & "
      f"{r['positive_pct']:.0f}/{r['negative_pct']:.0f} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(f"Wrote {OUT_CSV}, {OUT_TEX}")


if __name__ == "__main__":
  main()
