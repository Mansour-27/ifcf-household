#!/usr/bin/env python3
"""Recompute N-subsampling CI half-widths from current ablation (post-gate)."""

from __future__ import annotations

import csv
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
OUT_CSV = ROOT / "results" / "convergence_M7_M8.csv"
OUT_TEX = ROOT / "results" / "generated_convergence_table.tex"
TARGET = 0.001  # CI half-width target for mean paired Δ


def main() -> None:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_rep: dict[int, dict[str, dict]] = {}
  for r in rows:
    if r["configuration"] not in ("M7", "M8"):
      continue
    by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r

  diffs = []
  sec_diffs = []
  priv_diffs = []
  for rid in sorted(by_rep):
    d = by_rep[rid]
    if "M7" not in d or "M8" not in d:
      continue
    diffs.append(float(d["M7"]["residual_loss"]) - float(d["M8"]["residual_loss"]))
    sec_diffs.append(float(d["M7"]["security_nrl"]) - float(d["M8"]["security_nrl"]))
    priv_diffs.append(float(d["M7"]["privacy_nrl"]) - float(d["M8"]["privacy_nrl"]))

  out = []
  for n in (20, 50, 100, 200, 500):
    if n > len(diffs):
      continue
    sample = diffs[:n]
    mean = statistics.mean(sample)
    sd = statistics.stdev(sample) if n > 1 else 0.0
    half = 1.96 * sd / math.sqrt(n)
    out.append({
      "N": n,
      "mean_M7_minus_M8": round(mean, 8),
      "ci_half_width": round(half, 8),
      "meets_target_0p001": half <= TARGET,
      "mean_sec_diff": round(statistics.mean(sec_diffs[:n]), 8),
      "mean_priv_diff": round(statistics.mean(priv_diffs[:n]), 8),
      "sec_ci_half_width": round(1.96 * statistics.stdev(sec_diffs[:n]) / math.sqrt(n), 8) if n > 1 else 0.0,
      "priv_ci_half_width": round(1.96 * statistics.stdev(priv_diffs[:n]) / math.sqrt(n), 8) if n > 1 else 0.0,
    })

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=out[0].keys())
    w.writeheader()
    w.writerows(out)

  lines = [
    r"% Auto-generated convergence table",
    r"\begin{tabular}{@{}rcccc@{}}",
    r"\toprule",
    r"$N$ & Mean $\Delta$ & Half-width & Sec.\ half-width & Priv.\ half-width \\",
    r"\midrule",
  ]
  for r in out:
    mark = r"\checkmark" if r["meets_target_0p001"] else "--"
    lines.append(
      f"{r['N']} & {r['mean_M7_minus_M8']:+.4f} & {r['ci_half_width']:.4f}{(' '+mark) if r['N']==500 else ''} & "
      f"{r['sec_ci_half_width']:.4f} & {r['priv_ci_half_width']:.4f} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(f"Wrote {OUT_CSV}, {OUT_TEX}")
  for r in out:
    print(r)


if __name__ == "__main__":
  main()
