#!/usr/bin/env python3
"""Between-profile contrasts of M7-M8 paired NRL deltas (P2-P1, P3-P1)."""

from __future__ import annotations

import csv
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "profile_sweep_raw.csv"
SUMMARY = ROOT / "results" / "profile_sweep_summary.csv"
DOC = ROOT / "docs" / "PROFILE_BETWEEN_CONTRASTS.md"
OUT_CSV = ROOT / "results" / "profile_between_contrasts.csv"
BOOT_SEED = 20260722
B = 2000


def boot_mean_ci(xs, seed, n_boot=B):
  rng = random.Random(seed)
  n = len(xs)
  means = [statistics.mean(xs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(xs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def boot_diff_of_means(a, b, seed, n_boot=B):
  """Independent two-sample bootstrap of mean(a)-mean(b)."""
  rng = random.Random(seed)
  na, nb = len(a), len(b)
  diffs = []
  for _ in range(n_boot):
    ma = statistics.mean(a[rng.randrange(na)] for _ in range(na))
    mb = statistics.mean(b[rng.randrange(nb)] for _ in range(nb))
    diffs.append(ma - mb)
  diffs.sort()
  point = statistics.mean(a) - statistics.mean(b)
  return point, diffs[int(0.025 * n_boot)], diffs[int(0.975 * n_boot)]


def se_from_ci(lo, hi):
  return (hi - lo) / (2 * 1.96)


def main() -> int:
  if not RAW.exists():
    # Fallback exploratory note from summary only
    rows = list(csv.DictReader(SUMMARY.open(encoding="utf-8")))
    by = {r["profile"]: r for r in rows}
    lines = [
      "# Profile Between-Contrasts",
      "",
      "Raw profile replications were **not** found under `results/raw/` or "
      "`results/profile_sweep_raw.csv`. Bootstrap of pair-level between-profile "
      "contrasts is therefore **not** possible from `profile_sweep_summary.csv` alone.",
      "",
      "## Exploratory SE under independence (summary CIs)",
      "",
      "Using reported CI half-widths: `SE ≈ (hi-lo)/(2*1.96)`, then "
      "`SE_diff = sqrt(SE1^2 + SE2^2)` for independent profile means of "
      "`Δ = NRL_M7 - NRL_M8`.",
      "",
    ]
    for other in ("P2", "P3"):
      p1, po = by["P1"], by[other]
      d1 = float(p1["M7_minus_M8"]); do = float(po["M7_minus_M8"])
      se1 = se_from_ci(float(p1["diff_boot_ci95_lo"]), float(p1["diff_boot_ci95_hi"]))
      seo = se_from_ci(float(po["diff_boot_ci95_lo"]), float(po["diff_boot_ci95_hi"]))
      delta = do - d1
      se_d = (se1**2 + seo**2) ** 0.5
      lines += [
        f"### Δ_{other} − Δ_P1",
        f"- Point (from summary means): {delta:+.6f}",
        f"- Exploratory SE (independence): {se_d:.6f}",
        f"- Approx z = point/SE: {delta/se_d if se_d else float('nan'):+.3f}",
        "",
      ]
    DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", DOC, "(summary-only exploratory)")
    return 0

  by_prof: dict[str, list[float]] = {}
  with RAW.open(encoding="utf-8") as f:
    for row in csv.DictReader(f):
      by_prof.setdefault(row["profile"], []).append(float(row["paired_diff"]))

  # Also exploratory SE from summary for documentation cross-check
  summary = {r["profile"]: r for r in csv.DictReader(SUMMARY.open(encoding="utf-8"))}

  out_rows = []
  lines = [
    "# Profile Between-Contrasts",
    "",
    "## Data source",
    "",
    f"Found paired replication diffs in `{RAW.relative_to(ROOT)}` "
    f"(n={ {k: len(v) for k,v in sorted(by_prof.items())} }).",
    "Profiles use **independent** seed bases (P1 from primary ablation; "
    "P2–P6 from profile sweep), so between-profile contrasts are **not** "
    "paired at the replication level. We bootstrap the difference of means "
    "with independent resampling.",
    "",
    f"Bootstrap: B={B}, seed={BOOT_SEED}, percentile 95% CI on "
    r"$\bar\Delta_{P_j}-\bar\Delta_{P1}$ where $\Delta=\mathrm{NRL}_{M7}-\mathrm{NRL}_{M8}$.",
    "",
    "| Contrast | Point | 95% boot CI | CI excludes 0? |",
    "|---|---:|---|:---:|",
  ]

  for j, other in enumerate(("P2", "P3")):
    point, lo, hi = boot_diff_of_means(
      by_prof[other], by_prof["P1"], seed=BOOT_SEED + 100 + j
    )
    excludes = "yes" if (lo > 0 or hi < 0) else "no"
    out_rows.append({
      "contrast": f"mean_delta_{other}_minus_mean_delta_P1",
      "point": round(point, 8),
      "boot_ci95_lo": round(lo, 8),
      "boot_ci95_hi": round(hi, 8),
      "ci_excludes_zero": excludes,
      "n_P1": len(by_prof["P1"]),
      "n_other": len(by_prof[other]),
      "mean_delta_P1": round(statistics.mean(by_prof["P1"]), 8),
      f"mean_delta_{other}": round(statistics.mean(by_prof[other]), 8),
      "method": "independent_two_sample_bootstrap_diff_of_means",
      "B": B,
      "seed": BOOT_SEED + 100 + j,
    })
    lines.append(
      f"| $\\bar\\Delta_{{{other}}}-\\bar\\Delta_{{P1}}$ | {point:+.6f} | "
      f"[{lo:+.6f}, {hi:+.6f}] | {excludes} |"
    )

  lines += [
    "",
    "## Within-profile means (reference)",
    "",
  ]
  for p in ("P1", "P2", "P3"):
    m, lo, hi = boot_mean_ci(by_prof[p], seed=BOOT_SEED + ord(p[-1]))
    lines.append(f"- {p}: mean Δ={m:+.6f}, boot CI [{lo:+.6f}, {hi:+.6f}] (n={len(by_prof[p])})")

  lines += [
    "",
    "## Exploratory SE from summary CIs (cross-check only)",
    "",
    "If only `profile_sweep_summary.csv` were available, pair-level bootstrap "
    "would be impossible. Using SE≈(hi−lo)/(2·1.96) under independence:",
    "",
  ]
  for other in ("P2", "P3"):
    p1, po = summary["P1"], summary[other]
    d1 = float(p1["M7_minus_M8"]); do = float(po["M7_minus_M8"])
    se1 = se_from_ci(float(p1["diff_boot_ci95_lo"]), float(p1["diff_boot_ci95_hi"]))
    seo = se_from_ci(float(po["diff_boot_ci95_lo"]), float(po["diff_boot_ci95_hi"]))
    delta = do - d1
    se_d = (se1**2 + seo**2) ** 0.5
    lines.append(
      f"- Δ_{other}−Δ_P1 exploratory: point={delta:+.6f}, SE≈{se_d:.6f}, "
      f"z≈{delta/se_d:+.3f}"
    )

  lines += [
    "",
    "## Note",
    "",
    "`results/raw/` contains only `ablation_replications.csv` (P1 primary). "
    "Between-profile raw diffs live in `results/profile_sweep_raw.csv`.",
    "",
  ]

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    # union of keys
    keys = []
    for r in out_rows:
      for k in r:
        if k not in keys:
          keys.append(k)
    w = csv.DictWriter(f, fieldnames=keys)
    w.writeheader()
    w.writerows(out_rows)

  DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print("wrote", OUT_CSV)
  print("wrote", DOC)
  for r in out_rows:
    print(r["contrast"], r["point"], r["boot_ci95_lo"], r["boot_ci95_hi"], r["ci_excludes_zero"])
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
