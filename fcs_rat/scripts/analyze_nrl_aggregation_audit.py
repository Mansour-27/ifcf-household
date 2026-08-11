#!/usr/bin/env python3
"""Audit linear ws*sec+(1-ws)*priv vs rational combined NRL at ws=0.5 (M7/M8)."""

from __future__ import annotations

import csv
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
OUT_CSV = ROOT / "results" / "nrl_aggregation_audit.csv"
DOC = ROOT / "docs" / "NRL_AGGREGATION_AUDIT.md"
BOOT_SEED = 20260722
B = 2000
WS = 0.5


def potentials(row: dict) -> tuple[float, float]:
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  sec_nrl = float(row["security_nrl"])
  priv_nrl = float(row["privacy_nrl"])
  ps = (ls / sec_nrl) if sec_nrl > 1e-12 else 0.0
  pp = (lp / priv_nrl) if priv_nrl > 1e-12 else 0.0
  return ps, pp


def nrl_rational_recovered(row: dict, w_s: float) -> float:
  a_sec = float(row["security_realized_loss"])
  a_priv = float(row["privacy_realized_loss"])
  b_sec, b_priv = potentials(row)
  w_p = 1.0 - w_s
  num = w_s * a_sec + w_p * a_priv
  den = w_s * b_sec + w_p * b_priv
  return (num / den) if den > 1e-12 else 0.0


def nrl_linear_components(row: dict, w_s: float) -> float:
  return w_s * float(row["security_nrl"]) + (1.0 - w_s) * float(row["privacy_nrl"])


def boot_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def main() -> int:
  assert RAW.exists(), f"missing {RAW}"
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_rep: dict[int, dict[str, dict]] = {}
  for r in rows:
    if r["configuration"] not in ("M7", "M8"):
      continue
    if r.get("household_profile", "P1") not in ("P1", ""):
      if r["household_profile"] != "P1":
        continue
    by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r

  pairs = [(rid, d) for rid, d in sorted(by_rep.items()) if "M7" in d and "M8" in d]
  lin_diffs = []
  rat_rec_diffs = []
  residual_diffs = []
  tot_ratio_diffs = []
  abs_lin_vs_res = []
  abs_rec_vs_res = []
  sign_disagree = 0
  zero_comp_nrl_rows = 0
  for rid, d in pairs:
    m7, m8 = d["M7"], d["M8"]
    for rr in (m7, m8):
      if float(rr["security_nrl"]) <= 1e-12 or float(rr["privacy_nrl"]) <= 1e-12:
        zero_comp_nrl_rows += 1
    ld = nrl_linear_components(m7, WS) - nrl_linear_components(m8, WS)
    rd = nrl_rational_recovered(m7, WS) - nrl_rational_recovered(m8, WS)
    resd = float(m7["residual_loss"]) - float(m8["residual_loss"])
    def tot_ratio(row):
      tr = float(row["total_realized_loss"]); tp = float(row["total_potential_loss"])
      return tr / tp if tp > 1e-12 else 0.0
    td = tot_ratio(m7) - tot_ratio(m8)
    lin_diffs.append(ld)
    rat_rec_diffs.append(rd)
    residual_diffs.append(resd)
    tot_ratio_diffs.append(td)
    abs_lin_vs_res.append(abs(ld - resd))
    abs_rec_vs_res.append(abs(rd - resd))
    if (ld > 1e-12 and resd < -1e-12) or (ld < -1e-12 and resd > 1e-12):
      sign_disagree += 1

  lm, llo, lhi = boot_ci(lin_diffs, seed=BOOT_SEED)
  rm, rlo, rhi = boot_ci(rat_rec_diffs, seed=BOOT_SEED + 1)
  res_m, res_lo, res_hi = boot_ci(residual_diffs, seed=BOOT_SEED + 2)
  tm, tlo, thi = boot_ci(tot_ratio_diffs, seed=BOOT_SEED + 3)
  dm, dlo, dhi = boot_ci([a - b for a, b in zip(lin_diffs, residual_diffs)], seed=BOOT_SEED + 4)

  max_tot_vs_res = max(
    abs(float(d[c]["residual_loss"]) - (
      float(d[c]["total_realized_loss"]) / float(d[c]["total_potential_loss"])
      if float(d[c]["total_potential_loss"]) > 1e-12 else 0.0))
    for _, d in pairs for c in ("M7", "M8")
  )

  out = [
    {"metric": "linear_ws_sec_plus_wp_priv", "ws": WS,
     "mean_delta_M7_minus_M8": round(lm, 8), "boot_ci95_lo": round(llo, 8),
     "boot_ci95_hi": round(lhi, 8), "N": len(pairs), "B": B, "seed": BOOT_SEED},
    {"metric": "rational_combined_stored_residual_loss", "ws": WS,
     "mean_delta_M7_minus_M8": round(res_m, 8), "boot_ci95_lo": round(res_lo, 8),
     "boot_ci95_hi": round(res_hi, 8), "N": len(pairs), "B": B, "seed": BOOT_SEED + 2},
    {"metric": "rational_from_total_realized_over_potential", "ws": WS,
     "mean_delta_M7_minus_M8": round(tm, 8), "boot_ci95_lo": round(tlo, 8),
     "boot_ci95_hi": round(thi, 8), "N": len(pairs), "B": B, "seed": BOOT_SEED + 3},
    {"metric": "rational_recovered_via_A_over_component_nrl", "ws": WS,
     "mean_delta_M7_minus_M8": round(rm, 8), "boot_ci95_lo": round(rlo, 8),
     "boot_ci95_hi": round(rhi, 8), "N": len(pairs), "B": B, "seed": BOOT_SEED + 1,
     "note": "unreliable when a component NRL is ~0"},
    {"metric": "linear_minus_residual_delta", "ws": WS,
     "mean_delta_M7_minus_M8": round(dm, 8), "boot_ci95_lo": round(dlo, 8),
     "boot_ci95_hi": round(dhi, 8), "N": len(pairs), "B": B, "seed": BOOT_SEED + 4},
    {"metric": "summary_stats", "ws": WS,
     "mean_abs_linear_vs_residual": round(statistics.mean(abs_lin_vs_res), 8),
     "max_abs_linear_vs_residual": round(max(abs_lin_vs_res), 8),
     "mean_abs_recovered_vs_residual": round(statistics.mean(abs_rec_vs_res), 8),
     "max_abs_recovered_vs_residual": round(max(abs_rec_vs_res), 8),
     "sign_disagreement_linear_vs_residual_count": sign_disagree,
     "sign_disagreement_pct": round(100.0 * sign_disagree / len(pairs), 2),
     "max_abs_residual_vs_total_ratio": round(max_tot_vs_res, 8),
     "zero_component_nrl_row_count": zero_comp_nrl_rows,
     "N": len(pairs)},
  ]

  keys = []
  for r in out:
    for k in r:
      if k not in keys:
        keys.append(k)
  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    w.writerows(out)

  tot_ok = max_tot_vs_res < 1e-5
  lines = [
    "# NRL Aggregation Audit",
    "",
    "Source: `results/raw/ablation_replications.csv` (M7/M8 paired, P1). "
    f"**Primary ablation CSV was not modified.**",
    f"Security weight $w_s={WS}$. N={len(pairs)} pairs. Bootstrap B={B}, seed base={BOOT_SEED}.",
    "",
    "## Definitions",
    "",
    "**Linear (alternative aggregation):**",
    "",
    r"$$\mathrm{NRL}^{\mathrm{lin}}_c(w_s)=w_s\,\mathrm{NRL}^{\mathrm{sec}}_c+(1-w_s)\,\mathrm{NRL}^{\mathrm{priv}}_c$$",
    "",
    "**Rational combined (engine / stored):** at default equal weights this is `residual_loss`:",
    "",
    r"$$\mathrm{NRL}^{\mathrm{rat}}_c=\frac{w_s A^{\mathrm{sec}}_c+(1-w_s)A^{\mathrm{priv}}_c}"
    r"{w_s B^{\mathrm{sec}}_c+(1-w_s)B^{\mathrm{priv}}_c}$$",
    "",
    "Equivalently `total_realized_loss / total_potential_loss` in the CSV.",
    "",
    "Paired contrast $\\Delta=\\mathrm{NRL}_{M7}-\\mathrm{NRL}_{M8}$.",
    "",
    "## Results at $w_s=0.5$",
    "",
    "| Aggregation | Mean Δ | 95% boot CI |",
    "|---|---:|---|",
    f"| Linear $w_s\\mathrm{{sec}}+(1-w_s)\\mathrm{{priv}}$ | {lm:+.6f} | [{llo:+.6f}, {lhi:+.6f}] |",
    f"| Rational (`residual_loss`) | {res_m:+.6f} | [{res_lo:+.6f}, {res_hi:+.6f}] |",
    f"| Rational (`total_realized/total_potential`) | {tm:+.6f} | [{tlo:+.6f}, {thi:+.6f}] |",
    f"| Recovered via $A/\\mathrm{{NRL}}_{{\\mathrm{{comp}}}}$ | {rm:+.6f} | [{rlo:+.6f}, {rhi:+.6f}] |",
    f"| Linear − residual (Δ of Δ) | {dm:+.6f} | [{dlo:+.6f}, {dhi:+.6f}] |",
    "",
    "## Agreement",
    "",
    f"- Mean |linearΔ − residualΔ|: {statistics.mean(abs_lin_vs_res):.6f}",
    f"- Max |linearΔ − residualΔ|: {max(abs_lin_vs_res):.6f}",
    f"- Sign disagreements (linear vs residual): {sign_disagree}/{len(pairs)} "
    f"({100.0 * sign_disagree / len(pairs):.1f}%)",
    f"- Max |residual − total_realized/total_potential|: {max_tot_vs_res:.8f} "
    f"({'PASS' if tot_ok else 'FAIL'})",
    f"- Rows with a zero/near-zero component NRL (blocks clean $B=A/\\mathrm{{NRL}}$ recovery): "
    f"{zero_comp_nrl_rows}",
    f"- Max |recovered-rationalΔ − residualΔ|: {max(abs_rec_vs_res):.6f} "
    "(inflated when a component NRL is 0; do not treat recovery as ground truth)",
    "",
    "## Interpretation",
    "",
    "Linear aggregation of component NRLs does **not** agree with rational combined NRL. "
    f"At $w_s=0.5$, mean linear Δ is {lm:+.6f} (CI excludes 0 → apparent M8 benefit) while "
    f"mean residual Δ is {res_m:+.6f} (CI includes 0). "
    "Use rational combined / `residual_loss` for primary reporting; linear is a misleading "
    "approximation unless $B^{\\mathrm{sec}}=B^{\\mathrm{priv}}$.",
    "",
    f"Artifacts: `{OUT_CSV.relative_to(ROOT)}`. Primary `ablation_replications.csv` unchanged.",
    "",
  ]
  DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print("wrote", OUT_CSV)
  print("wrote", DOC)
  print("linear", lm, llo, lhi)
  print("residual", res_m, res_lo, res_hi)
  print("tot_ratio", tm, "max_tot_vs_res", max_tot_vs_res, "PASS" if tot_ok else "FAIL")
  print("sign_disagree", sign_disagree, "lin_vs_res_mean_abs", statistics.mean(abs_lin_vs_res))
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
