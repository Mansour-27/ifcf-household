#!/usr/bin/env python3
"""Full weight-sweep table with bootstrap CIs from primary ablation CSV."""

from __future__ import annotations

import csv
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
EXACT_POT = ROOT / "results" / "derived" / "exact_potentials_from_traces.csv"
OUT_CSV = ROOT / "results" / "weight_sweep.csv"
OUT_TEX = ROOT / "results" / "generated_weight_table.tex"
OUT_FIG = ROOT / "figures" / "weight_sweep_delta.pdf"
BOOT_SEED = 20260717
B = 5000

_exact_by_seed: dict[int, tuple[float, float]] | None = None


def _load_exact_potentials() -> dict[int, tuple[float, float]]:
  """Exact B_sec, B_priv derived from frozen seeds + trace generator (no behavioural sim)."""
  global _exact_by_seed
  if _exact_by_seed is None:
    _exact_by_seed = {}
    if EXACT_POT.exists():
      for r in csv.DictReader(EXACT_POT.open(encoding="utf-8")):
        _exact_by_seed[int(r["seed"])] = (
          float(r["security_potential_loss"]),
          float(r["privacy_potential_loss"]),
        )
  return _exact_by_seed


def component_nrl(row: dict, w_s: float) -> float:
  """Exact per-replication combined NRL under manuscript Eq. (12).

  Endpoints use the stored engine realizations of Eq. (12):
  privacy_nrl (w_s=0), residual_loss (w_s=0.5), security_nrl (w_s=1).
  Interior weights use exact per-trace B_sec and B_priv from
  results/derived/exact_potentials_from_traces.csv (derived from the pinned
  trace generator and frozen seeds only; no M7/M8 behavioural transitions).
  """
  if w_s == 0.0:
    return float(row["privacy_nrl"])
  if w_s == 1.0:
    return float(row["security_nrl"])
  if w_s == 0.5:
    return float(row["residual_loss"])
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  exact = _load_exact_potentials()
  seed = int(row["seed"])
  if seed not in exact:
    raise KeyError(f"Missing exact potentials for seed={seed}; run derive_exact_potentials.py")
  bs, bp = exact[seed]
  w_p = 1.0 - w_s
  num = w_s * ls + w_p * lp
  den = w_s * bs + w_p * bp
  return (num / den) if den > 1e-12 else 0.0


def component_nrl_reconstructed(row: dict, w_s: float) -> float:
  """Phase-2 reconstructed estimator (audit only): recover B from rounded
  component NRLs and rescale to the stored total potential. Not used for
  principal displays once exact potentials are available."""
  if w_s == 0.0:
    return float(row["privacy_nrl"])
  if w_s == 1.0:
    return float(row["security_nrl"])
  if w_s == 0.5:
    return float(row["residual_loss"])
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  sec_nrl = float(row["security_nrl"])
  priv_nrl = float(row["privacy_nrl"])
  bs = (ls / sec_nrl) if sec_nrl > 1e-12 else 0.0
  bp = (lp / priv_nrl) if priv_nrl > 1e-12 else 0.0
  b_total = 2.0 * float(row["total_potential_loss"])
  if bs + bp > 1e-12:
    scale = b_total / (bs + bp)
    bs *= scale
    bp *= scale
  w_p = 1.0 - w_s
  num = w_s * ls + w_p * lp
  den = w_s * bs + w_p * bp
  return (num / den) if den > 1e-12 else 0.0


def component_nrl_unrescaled(row: dict, w_s: float) -> float:
  """Pre-Phase-2 unrescaled-recovery estimator (audit only)."""
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  sec_nrl = float(row["security_nrl"])
  priv_nrl = float(row["privacy_nrl"])
  ps = (ls / sec_nrl) if sec_nrl > 1e-12 else 0.0
  pp = (lp / priv_nrl) if priv_nrl > 1e-12 else 0.0
  w_p = 1.0 - w_s
  num = w_s * ls + w_p * lp
  den = w_s * ps + w_p * pp
  return (num / den) if den > 1e-12 else 0.0


def bootstrap_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def main() -> None:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_rep = {}
  for r in rows:
    if r["configuration"] not in ("M7", "M8"):
      continue
    by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r

  # Endpoint component paired diffs (for mathematical explanation)
  sec_diffs = []
  priv_diffs = []
  for rid, d in sorted(by_rep.items()):
    sec_diffs.append(float(d["M7"]["security_nrl"]) - float(d["M8"]["security_nrl"]))
    priv_diffs.append(float(d["M7"]["privacy_nrl"]) - float(d["M8"]["privacy_nrl"]))
  sec_m, sec_lo, sec_hi = bootstrap_ci(sec_diffs)
  priv_m, priv_lo, priv_hi = bootstrap_ci(priv_diffs)

  out_rows = []
  for i in range(11):
    w_s = i / 10.0
    diffs = []
    m7s = []
    m8s = []
    pos = null = neg = 0
    for rid, d in sorted(by_rep.items()):
      v7 = component_nrl(d["M7"], w_s)
      v8 = component_nrl(d["M8"], w_s)
      diff = v7 - v8
      diffs.append(diff)
      m7s.append(v7)
      m8s.append(v8)
      if abs(diff) < 1e-12:
        null += 1
      elif diff > 0:
        pos += 1
      else:
        neg += 1
    n = len(diffs)
    dm, dlo, dhi = bootstrap_ci(diffs)
    out_rows.append({
      "w_s": w_s,
      "w_p": 1.0 - w_s,
      "M7_mean_nrl": round(statistics.mean(m7s), 6),
      "M8_mean_nrl": round(statistics.mean(m8s), 6),
      "mean_diff_M7_minus_M8": round(dm, 6),
      "diff_boot_ci95_lo": round(dlo, 6),
      "diff_boot_ci95_hi": round(dhi, 6),
      "positive_pct": round(100.0 * pos / n, 1),
      "null_pct": round(100.0 * null / n, 1),
      "negative_pct": round(100.0 * neg / n, 1),
      "N": n,
      "note": (
        "privacy_only" if w_s == 0 else
        "security_only" if w_s == 1 else
        "equal_weight_reference" if w_s == 0.5 else ""
      ),
      "mean_sec_diff_M7_minus_M8": round(sec_m, 6),
      "mean_priv_diff_M7_minus_M8": round(priv_m, 6),
    })

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=out_rows[0].keys())
    w.writeheader()
    w.writerows(out_rows)

  lines = [
    r"% Auto-generated weight sweep — positive $\Delta$ favors M8",
    r"\begin{tabular}{ccccccc}",
    r"\toprule",
    r"$w_s$ & $w_p$ & M7 & M8 & $\Delta$ & 95\% boot CI & $+\%$/0\%/$-\%$ \\",
    r"\midrule",
  ]
  for r in out_rows:
    mark = ""
    if r["w_s"] == 0.5:
      mark = r"\textit{ref}"
    elif r["w_s"] == 0.0:
      mark = r"priv"
    elif r["w_s"] == 1.0:
      mark = r"sec"
    lines.append(
      f"{r['w_s']:.1f}{(' ('+mark+')') if mark else ''} & {r['w_p']:.1f} & "
      f"{r['M7_mean_nrl']:.4f} & {r['M8_mean_nrl']:.4f} & "
      f"{r['mean_diff_M7_minus_M8']:+.4f} & "
      f"$[{r['diff_boot_ci95_lo']:+.4f},{r['diff_boot_ci95_hi']:+.4f}]$ & "
      f"{r['positive_pct']:.1f}/{r['null_pct']:.1f}/{r['negative_pct']:.1f} \\\\"
    )
  lines += [
    r"\bottomrule",
    r"\end{tabular}",
    f"% Component paired means: sec Δ={sec_m:+.4f} [{sec_lo:+.4f},{sec_hi:+.4f}]; "
    f"priv Δ={priv_m:+.4f} [{priv_lo:+.4f},{priv_hi:+.4f}]",
  ]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

  try:
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42
    mpl.rcParams["font.family"] = "DejaVu Sans"
  except ImportError:
    pass
  else:
    xs = [r["w_s"] for r in out_rows]
    ys = [r["mean_diff_M7_minus_M8"] for r in out_rows]
    lo = [r["diff_boot_ci95_lo"] for r in out_rows]
    hi = [r["diff_boot_ci95_hi"] for r in out_rows]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.fill_between(xs, lo, hi, alpha=0.25, color="#4C78A8")
    ax.plot(xs, ys, marker="o", color="#4C78A8")
    ax.axhline(0, color="gray", linestyle="--")
    ax.axvline(0.5, color="orange", linestyle=":", label="equal-weight reference")
    for a, b in zip(out_rows, out_rows[1:]):
      if a["mean_diff_M7_minus_M8"] * b["mean_diff_M7_minus_M8"] < 0:
        ax.axvspan(a["w_s"], b["w_s"], color="red", alpha=0.1, label="sign-change region")
        break
    ax.set_xlabel(r"$w_s$ (security weight); $w_p=1-w_s$")
    ax.set_ylabel(r"Mean $\Delta$ = NRL(M7)$-$NRL(M8)")
    # Title omitted: Elsevier prefers captions outside the image area.
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG)
    plt.close(fig)

  print(f"Wrote {OUT_CSV}, {OUT_TEX}")
  print(f"Component: sec Δ={sec_m:+.4f} [{sec_lo:+.4f},{sec_hi:+.4f}]; priv Δ={priv_m:+.4f} [{priv_lo:+.4f},{priv_hi:+.4f}]")


if __name__ == "__main__":
  main()
