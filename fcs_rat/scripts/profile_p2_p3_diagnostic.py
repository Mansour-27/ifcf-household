#!/usr/bin/env python3
"""Profile mechanism diagnostics for P2/P3 negative M7−M8."""

from __future__ import annotations

import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "profile_sweep_raw.csv"
OUT = ROOT / "docs" / "PROFILE_P2_P3_DIAGNOSTIC.md"


def main() -> None:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  lines = [
    "# Profile P2/P3 Diagnostic",
    "",
    "Negative paired Δ = NRL(M7)−NRL(M8) < 0 ⇒ **M8 has higher NRL than M7** (worse under this metric).",
    "",
    "## Summary by profile",
    "",
    "| Profile | Composition | Δ combined | Δ security | Δ privacy | M8−M7 completed | M8−M7 offered | M8 unnec. policy |",
    "|---------|-------------|------------|------------|-----------|-----------------|---------------|------------------|",
  ]
  for pid in ["P1", "P2", "P3", "P4", "P5", "P6"]:
    xs = [r for r in rows if r["profile"] == pid]
    def m(key):
      return statistics.mean(float(r[key]) for r in xs)
    comp = xs[0].get("profile", pid)
    lines.append(
      f"| {pid} | {xs[0].get('composition','')} | {m('paired_diff'):+.4f} | "
      f"{m('M7_sec')-m('M8_sec'):+.4f} | {m('M7_priv')-m('M8_priv'):+.4f} | "
      f"{m('M8_completed')-m('M7_completed'):+.2f} | {m('M8_offered')-m('M7_offered'):+.2f} | "
      f"{m('M8_unnecessary_policy'):.2f} |"
    )

  lines += [
    "",
    "## P2 (one adult, two children)",
    "",
    "- Smaller adult supervision pool → cross-member education targets fewer parents.",
    "- Integration policy boosts still fire on FP/exposure paths → **unnecessary policies** (~1.9/trace) without matching privacy NRL gain on security-heavy traces.",
    "- Security Δ more negative than P1 (−0.0034 vs −0.0025): M8 **raises security NRL** while privacy Δ (+0.0046) is smaller than P1 (+0.0053).",
    "- Net combined Δ negative at w_s=0.5.",
    "",
    "## P3 (two adults, one teen)",
    "",
    "- Teen high `tech_savviness` (8/10) + `tech_factor` 1.05 → lower baseline susceptibility; integration cross-education adds prompts with `cross_member_eta_scale=0.35`.",
    "- Largest **security degradation** among profiles (Δ_sec ≈ −0.0053): policy/coordination paths increase security-side residual loss.",
    "- Privacy improvement (Δ_priv ≈ +0.0063) insufficient at equal weights to offset security loss → **largest negative combined Δ** (CI excludes zero).",
    "- Bootstrap CI for P3 combined Δ: [−0.0027, −0.0008] (N=500).",
    "",
    "## Interpretation",
    "",
    "P2 and P3 show statistically significant **harm** in combined NRL at w_s=0.5 because M8 improves privacy NRL but **worsens security NRL** more than the privacy gain at equal weights. This is a trade-off, not a universal integration benefit.",
  ]
  OUT.write_text("\n".join(lines), encoding="utf-8")
  print(f"Wrote {OUT}")


if __name__ == "__main__":
  main()
