#!/usr/bin/env python3
"""Operational outcomes with paired bootstrap 95% CIs (from ablation CSV)."""

from __future__ import annotations

import csv
import random
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
OUT_TEX = ROOT / "results" / "generated_operational_table.tex"
OUT_CSV = ROOT / "results" / "operational_outcomes_M7_M8.csv"
BOOT_SEED = 20260717
B = 5000

KEYS = [
  ("compromise_count", "Compromises", ".2f"),
  ("compromise_probability", "Compromise prob.", ".4f"),
  ("privacy_exposure_count", "Privacy exposures", ".2f"),
  ("security_realized_loss", "Sec.\ realized loss", ".3f"),
  ("privacy_realized_loss", "Priv.\ realized loss", ".3f"),
  ("unnecessary_policy_change_count", "FP-triggered pol.\ esc.", ".2f"),
  ("education_completed_count", "Edu.\ completions", ".2f"),
  ("benign_action_block_count", "Benign blocks", ".2f"),
  ("security_nrl", "Security NRL", ".4f"),
  ("privacy_nrl", "Privacy NRL", ".4f"),
  ("residual_loss", "Combined NRL", ".4f"),
]


def boot_ci(diffs: list[float], seed: int = BOOT_SEED, n_boot: int = B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def main() -> None:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_cfg: dict[str, list[dict]] = {"M7": [], "M8": []}
  for r in rows:
    if r["configuration"] in by_cfg:
      by_cfg[r["configuration"]].append(r)

  summary = []
  lines = [
    r"% Auto-generated operational outcomes with paired bootstrap CIs",
    r"\begin{tabular}{@{}lcccc@{}}",
    r"\toprule",
    r"Outcome & M7 & M8 & Paired $\Delta$ & 95\% CI \\",
    r"\midrule",
  ]
  for key, label, fmt in KEYS:
    by7 = {int(x["replication_id"]): float(x[key]) for x in by_cfg["M7"]}
    by8 = {int(x["replication_id"]): float(x[key]) for x in by_cfg["M8"]}
    diffs = [by7[i] - by8[i] for i in sorted(by7) if i in by8]
    m7 = statistics.mean(by7[i] for i in by7)
    m8 = statistics.mean(by8[i] for i in by8)
    dm, lo, hi = boot_ci(diffs)
    summary.append({
      "outcome": key,
      "M7_mean": round(m7, 6),
      "M8_mean": round(m8, 6),
      "mean_diff_M7_minus_M8": round(dm, 6),
      "diff_boot_ci95_lo": round(lo, 6),
      "diff_boot_ci95_hi": round(hi, 6),
    })
    lines.append(
      f"{label} & {m7:{fmt}} & {m8:{fmt}} & {dm:+{fmt}} & "
      f"$[{lo:+{fmt}},{hi:+{fmt}}]$ \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=summary[0].keys())
    w.writeheader()
    w.writerows(summary)
  print(f"Wrote {OUT_TEX}, {OUT_CSV}")


if __name__ == "__main__":
  main()
