#!/usr/bin/env python3
"""Audit weight-sweep mathematics against stored numerators/denominators."""

from __future__ import annotations

import csv
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
CSV_OUT = ROOT / "results" / "weight_sweep.csv"
DOC = ROOT / "docs" / "WEIGHT_SWEEP_MATH_AUDIT.md"
sys.path.insert(0, str(ROOT / "scripts"))
from run_weight_sweep import bootstrap_ci, component_nrl  # noqa: E402


def potentials(row: dict) -> tuple[float, float]:
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  sec_nrl = float(row["security_nrl"])
  priv_nrl = float(row["privacy_nrl"])
  ps = (ls / sec_nrl) if sec_nrl > 1e-12 else 0.0
  pp = (lp / priv_nrl) if priv_nrl > 1e-12 else 0.0
  return ps, pp


def nrl_exact(row: dict, w_s: float) -> float:
  """Exact combined NRL from realized losses and potential denominators."""
  a_sec = float(row["security_realized_loss"])
  a_priv = float(row["privacy_realized_loss"])
  b_sec, b_priv = potentials(row)
  w_p = 1.0 - w_s
  num = w_s * a_sec + w_p * a_priv
  den = w_s * b_sec + w_p * b_priv
  return (num / den) if den > 1e-12 else 0.0


def main() -> int:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_rep: dict[int, dict[str, dict]] = {}
  for r in rows:
    if r["configuration"] not in ("M7", "M8"):
      continue
    by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r

  # Prove linear formula fails at w_s=0.5
  sec_diffs = []
  priv_diffs = []
  rational_diffs = []
  for rid, d in sorted(by_rep.items()):
    sec_diffs.append(float(d["M7"]["security_nrl"]) - float(d["M8"]["security_nrl"]))
    priv_diffs.append(float(d["M7"]["privacy_nrl"]) - float(d["M8"]["privacy_nrl"]))
    rational_diffs.append(nrl_exact(d["M7"], 0.5) - nrl_exact(d["M8"], 0.5))

  mean_sec = statistics.mean(sec_diffs)
  mean_priv = statistics.mean(priv_diffs)
  linear_pred = 0.5 * mean_sec + 0.5 * mean_priv
  rational_mean = statistics.mean(rational_diffs)

  # Compare to weight_sweep.csv
  stored = {float(r["w_s"]): r for r in csv.DictReader(CSV_OUT.open(encoding="utf-8"))}
  mismatches = []
  for i in range(11):
    w_s = i / 10.0
    diffs = [nrl_exact(d["M7"], w_s) - nrl_exact(d["M8"], w_s) for _, d in sorted(by_rep.items())]
    # also via analysis helper
    diffs2 = [
      component_nrl(d["M7"], w_s) - component_nrl(d["M8"], w_s)
      for _, d in sorted(by_rep.items())
    ]
    dm, _, _ = bootstrap_ci(diffs)
    stored_dm = float(stored[w_s]["mean_diff_M7_minus_M8"])
    if abs(dm - stored_dm) > 5e-5:
      mismatches.append((w_s, dm, stored_dm))
    if max(abs(a - b) for a, b in zip(diffs, diffs2)) > 1e-12:
      mismatches.append((w_s, "helper_mismatch", None))

  # Zero-crossing explanation via mean curves
  zero_left = zero_right = None
  prev_w, prev_d = None, None
  for i in range(11):
    w_s = i / 10.0
    diffs = [nrl_exact(d["M7"], w_s) - nrl_exact(d["M8"], w_s) for _, d in sorted(by_rep.items())]
    dm = statistics.mean(diffs)
    if prev_d is not None and prev_d * dm < 0:
      zero_left, zero_right = prev_w, w_s
    prev_w, prev_d = w_s, dm

  lines = [
    "# Weight-Sweep Mathematics Audit",
    "",
    "## Exact definition",
    "",
    "For configuration $c$ and security weight $w\\in[0,1]$:",
    "",
    "$$",
    r"\mathrm{NRL}_c(w)=\frac{w A^{\mathrm{sec}}_c+(1-w)A^{\mathrm{priv}}_c}"
    r"{w B^{\mathrm{sec}}_c+(1-w)B^{\mathrm{priv}}_c}",
    "$$",
    "",
    "where $A$ are realized losses and $B$ are potential-loss denominators recovered as "
    "`realized_loss / component_nrl` from `ablation_replications.csv`.",
    "",
    "Paired contrast:",
    "",
    "$$",
    r"\Delta(w)=\mathrm{NRL}_{\mathrm{M7}}(w)-\mathrm{NRL}_{\mathrm{M8}}(w).",
    "$$",
    "",
    "## Why the linear formula is wrong",
    "",
    "The manuscript previously stated $\\Delta(w)=w\\Delta_{\\mathrm{sec}}+(1-w)\\Delta_{\\mathrm{priv}}$.",
    "That identity holds only if the security and privacy denominators are identical and common "
    "across configurations—which they are not.",
    "",
    f"- Mean $\\Delta_{{\\mathrm{{sec}}}}$ (component NRLs): {mean_sec:+.6f}",
    f"- Mean $\\Delta_{{\\mathrm{{priv}}}}$ (component NRLs): {mean_priv:+.6f}",
    f"- Linear prediction at $w_s=0.5$: {linear_pred:+.6f}",
    f"- Exact rational mean $\\Delta(0.5)$: {rational_mean:+.6f}",
    f"- Absolute discrepancy: {abs(linear_pred - rational_mean):.6f}",
    "",
    "## Verification vs `weight_sweep.csv`",
    "",
    f"- Rows checked: 11",
    f"- Mismatches (|recomputed−stored| > 5e-5): {len(mismatches)}",
    "",
    "## Zero crossing",
    "",
    (
      f"Mean $\\Delta(w)$ changes sign between $w_s={zero_left}$ and $w_s={zero_right}$. "
      if zero_left is not None else
      "No sign change detected on the grid."
    ),
    "",
    "Because $\\Delta(w)$ is a difference of *ratios*, the zero of the mean curve is not the "
    "weighted-average root $w^*=\\Delta_{\\mathrm{priv}}/(\\Delta_{\\mathrm{priv}}-\\Delta_{\\mathrm{sec}})$. "
    "At equal component weights the privacy gain still appears in the privacy numerator/denominator "
    "pair while the security loss appears in the security pair; the combined fraction can therefore "
    "favour M7 (negative $\\Delta$) even when a naive average of component-$\\Delta$ values remains positive.",
    "",
    "## Conclusion",
    "",
    "Analysis script `run_weight_sweep.py` already implements the rational definition. "
    "Manuscript text must not describe $\\Delta(w)$ as a linear combination of component-NRL differences.",
    "",
  ]
  DOC.write_text("\n".join(lines), encoding="utf-8")
  print(f"Wrote {DOC}")
  print(f"linear_pred={linear_pred:+.6f} rational={rational_mean:+.6f} mismatches={len(mismatches)}")
  return 0 if not mismatches else 1


if __name__ == "__main__":
  raise SystemExit(main())
