#!/usr/bin/env python3
"""Generate profile sweep LaTeX tables (main + supplementary burden columns)."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUM = ROOT / "results" / "profile_sweep_summary.csv"
OUT = ROOT / "results" / "generated_profile_table.tex"
OUT_SUPP = ROOT / "results" / "generated_profile_burden_table.tex"


def main() -> None:
  rows = list(csv.DictReader(SUM.open(encoding="utf-8")))
  lines = [
    r"% Auto-generated profile table — $\Delta$ = NRL(M7)$-$NRL(M8); positive favors M8",
    r"\begin{tabular}{@{}lcccc@{}}",
    r"\toprule",
    r"Profile & Combined $\Delta$ & 95\% CI & Sec.\ $\Delta$ & Priv.\ $\Delta$ \\",
    r"\midrule",
  ]
  burden = [
    r"% Auto-generated profile burden table (supplement)",
    r"\begin{tabular}{@{}lccccc@{}}",
    r"\toprule",
    r"Profile & M7 alerts & M8 alerts & M7 completed & M8 completed & M8 FP pol.\ esc. \\",
    r"\midrule",
  ]
  for r in rows:
    lines.append(
      f"{r['profile']} & {float(r['M7_minus_M8']):+.4f} & "
      f"$[{float(r['diff_boot_ci95_lo']):+.4f},{float(r['diff_boot_ci95_hi']):+.4f}]$ & "
      f"{float(r['sec_diff_M7_minus_M8']):+.4f} & {float(r['priv_diff_M7_minus_M8']):+.4f} \\\\"
    )
    burden.append(
      f"{r['profile']} & {float(r['M7_alerts']):.1f} & {float(r['M8_alerts']):.1f} & "
      f"{float(r['M7_completed']):.1f} & {float(r['M8_completed']):.1f} & "
      f"{float(r['M8_unnecessary_policies']):.2f} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  burden += [r"\bottomrule", r"\end{tabular}"]
  OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
  OUT_SUPP.write_text("\n".join(burden) + "\n", encoding="utf-8")
  print(f"Wrote {OUT} and {OUT_SUPP}")


if __name__ == "__main__":
  main()
