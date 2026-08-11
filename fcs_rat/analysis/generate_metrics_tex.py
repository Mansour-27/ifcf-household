#!/usr/bin/env python3
"""Compute summary statistics, paired signs, and generated_metrics.tex from ablation CSV."""

from __future__ import annotations

import csv
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
OUT_TEX = ROOT / "results" / "generated_metrics.tex"
OUT_SUMMARY = ROOT / "results" / "summary_statistics.csv"
OUT_PAIRED = ROOT / "results" / "paired_M8_M7.csv"
OUT_TABLE = ROOT / "results" / "generated_ablation_table.tex"
OUT_SIGNS = ROOT / "results" / "paired_sign_counts.csv"


def mean_ci(values: list[float], z: float = 1.96) -> tuple[float, float, float, float]:
  n = len(values)
  if n == 0:
    return float("nan"), float("nan"), float("nan"), float("nan")
  m = statistics.mean(values)
  if n < 2:
    return m, m, m, 0.0
  sd = statistics.stdev(values)
  hw = z * sd / math.sqrt(n)
  return m, m - hw, m + hi if False else m + hw, sd  # noqa — keep hi path clear


def mean_ci2(values: list[float], z: float = 1.96):
  n = len(values)
  m = statistics.mean(values)
  if n < 2:
    return m, m, m, 0.0
  sd = statistics.stdev(values)
  hw = z * sd / math.sqrt(n)
  return m, m - hw, m + hw, sd


def main() -> None:
  if not RAW.exists():
    print(f"Missing {RAW}", file=sys.stderr)
    sys.exit(1)

  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_config: dict[str, list[dict]] = defaultdict(list)
  paired: dict[int, dict[str, dict]] = defaultdict(dict)

  for r in rows:
    cfg = r["configuration"]
    by_config[cfg].append(r)
    paired[int(r["replication_id"])][cfg] = r

  summary_rows = []
  for cfg in [f"M{i}" for i in range(9)]:
    vals = [float(x["residual_loss"]) for x in by_config[cfg]]
    sec = [float(x["security_nrl"]) for x in by_config[cfg]]
    priv = [float(x["privacy_nrl"]) for x in by_config[cfg]]
    edu = [float(x["education_intervention_count"]) for x in by_config[cfg]]
    m, lo, hi, sd = mean_ci2(vals)
    summary_rows.append({
      "configuration": cfg,
      "N": len(vals),
      "mean_residual_loss": round(m, 6),
      "median_residual_loss": round(statistics.median(vals), 6),
      "sd_residual_loss": round(sd, 6),
      "ci95_lo": round(lo, 6),
      "ci95_hi": round(hi, 6),
      "mean_security_nrl": round(statistics.mean(sec), 6),
      "mean_privacy_nrl": round(statistics.mean(priv), 6),
      "mean_compromise_prob": round(
        statistics.mean(float(x["compromise_probability"]) for x in by_config[cfg]), 6
      ),
      "mean_alert_count": round(
        statistics.mean(float(x["alert_count"]) for x in by_config[cfg]), 3
      ),
      "mean_edu_interventions": round(statistics.mean(edu), 3),
      "mean_learning_state": round(
        statistics.mean(float(x["mean_learning_state"]) for x in by_config[cfg]), 6
      ),
      "mean_policy_changes": round(
        statistics.mean(float(x["policy_change_count"]) for x in by_config[cfg]), 3
      ),
      "mean_unnecessary_policy": round(
        statistics.mean(float(x["unnecessary_policy_change_count"]) for x in by_config[cfg]), 3
      ),
    })

  OUT_SUMMARY.parent.mkdir(parents=True, exist_ok=True)
  with OUT_SUMMARY.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
    w.writeheader()
    w.writerows(summary_rows)

  diffs = []
  sec_diffs = []
  priv_diffs = []
  pos = null = neg = 0
  sec_pos = sec_null = sec_neg = 0
  priv_pos = priv_null = priv_neg = 0
  with OUT_PAIRED.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(
      f,
      fieldnames=[
        "replication_id", "M7_residual", "M8_residual",
        "M7_security_nrl", "M8_security_nrl", "M7_privacy_nrl", "M8_privacy_nrl",
        "paired_diff_M7_minus_M8", "paired_sec_diff", "paired_priv_diff", "sign",
      ],
    )
    w.writeheader()
    for rep, d in sorted(paired.items()):
      if "M7" not in d or "M8" not in d:
        continue
      v7 = float(d["M7"]["residual_loss"])
      v8 = float(d["M8"]["residual_loss"])
      s7 = float(d["M7"]["security_nrl"])
      s8 = float(d["M8"]["security_nrl"])
      p7 = float(d["M7"]["privacy_nrl"])
      p8 = float(d["M8"]["privacy_nrl"])
      diff = v7 - v8
      sdiff = s7 - s8
      pdiff = p7 - p8
      diffs.append(diff)
      sec_diffs.append(sdiff)
      priv_diffs.append(pdiff)
      for val, counters in (
        (diff, (pos, null, neg)),
        (sdiff, None),
        (pdiff, None),
      ):
        pass
      if abs(diff) < 1e-12:
        sign = "null"
        null += 1
      elif diff > 0:
        sign = "positive"
        pos += 1
      else:
        sign = "negative"
        neg += 1
      if abs(sdiff) < 1e-12:
        sec_null += 1
      elif sdiff > 0:
        sec_pos += 1
      else:
        sec_neg += 1
      if abs(pdiff) < 1e-12:
        priv_null += 1
      elif pdiff > 0:
        priv_pos += 1
      else:
        priv_neg += 1
      w.writerow({
        "replication_id": rep,
        "M7_residual": v7,
        "M8_residual": v8,
        "M7_security_nrl": s7,
        "M8_security_nrl": s8,
        "M7_privacy_nrl": p7,
        "M8_privacy_nrl": p8,
        "paired_diff_M7_minus_M8": diff,
        "paired_sec_diff": sdiff,
        "paired_priv_diff": pdiff,
        "sign": sign,
      })

  n_pairs = len(diffs)
  # Paired nonparametric bootstrap percentile CI for mean(M7−M8).
  # Canonical procedure: the bootstrap generator is separately reinitialised
  # with the same fixed seed for each contrast, producing reproducible common
  # resampling indices across outcomes (order-independent; not independent streams).
  import random as _random
  _B = 5000
  _SEED = 20260717
  def boot_ci(vals):
    rng = _random.Random(_SEED)
    boots = []
    for _ in range(_B):
      sample = [vals[rng.randrange(n_pairs)] for _ in range(n_pairs)]
      boots.append(statistics.mean(sample))
    boots.sort()
    return statistics.mean(vals), boots[int(0.025 * _B)], boots[int(0.975 * _B)]

  dm, dlo, dhi = boot_ci(diffs)
  sdm, sdlo, sdhi = boot_ci(sec_diffs)
  pdm, pdlo, pdhi = boot_ci(priv_diffs)
  dsd = statistics.stdev(diffs) if n_pairs > 1 else 0.0
  d_cohen = dm / dsd if dsd > 1e-12 else float("nan")

  def fmt_ci(lo, hi):
    # Math-mode interval with Unicode minus replaced by ASCII for TeX safety,
    # then wrapped so hyphens cannot be misread as minus signs in prose.
    return f"$[{lo:+.4f},{hi:+.4f}]$"

  with OUT_SIGNS.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["sign", "count", "percent"])
    w.writeheader()
    for name, cnt in [("positive_M8_better", pos), ("null", null), ("negative_M8_worse", neg)]:
      w.writerow({"sign": name, "count": cnt, "percent": round(100.0 * cnt / n_pairs, 2)})

  # Full ablation LaTeX table (all macros)
  lines = [
    r"% Auto-generated ablation table — do not edit",
    r"\begin{tabular}{lcccc}",
    r"\toprule",
    r"\textbf{Config} & Mean NRL & 95\% CI & Sec.\ NRL & Priv.\ NRL \\",
    r"\midrule",
  ]
  for r in summary_rows:
    lines.append(
      f"{r['configuration']} & {r['mean_residual_loss']:.4f} & "
      f"{r['ci95_lo']:.4f}--{r['ci95_hi']:.4f} & "
      f"{r['mean_security_nrl']:.4f} & {r['mean_privacy_nrl']:.4f} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TABLE.write_text("\n".join(lines) + "\n", encoding="utf-8")

  sm = {r["configuration"]: r for r in summary_rows}
  n = sm["M7"]["N"]
  tex = f"""% Auto-generated by analysis/generate_metrics_tex.py — do not edit manually
\\newcommand{{\\ReplicationCount}}{{{n}}}
\\newcommand{{\\AblationProfile}}{{P1}}
\\newcommand{{\\AblationScenario}}{{combined}}
\\newcommand{{\\EventsPerReplication}}{{120}}
\\newcommand{{\\MZeroRiskMean}}{{{sm['M0']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MZeroRiskCI}}{{{sm['M0']['ci95_lo']:.4f}--{sm['M0']['ci95_hi']:.4f}}}
\\newcommand{{\\MOneRiskMean}}{{{sm['M1']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MTwoRiskMean}}{{{sm['M2']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MThreeRiskMean}}{{{sm['M3']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MFourRiskMean}}{{{sm['M4']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MFiveRiskMean}}{{{sm['M5']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MSixRiskMean}}{{{sm['M6']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MSevenRiskMean}}{{{sm['M7']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MSevenRiskCI}}{{{sm['M7']['ci95_lo']:.4f}--{sm['M7']['ci95_hi']:.4f}}}
\\newcommand{{\\MEightRiskMean}}{{{sm['M8']['mean_residual_loss']:.4f}}}
\\newcommand{{\\MEightRiskCI}}{{{sm['M8']['ci95_lo']:.4f}--{sm['M8']['ci95_hi']:.4f}}}
\\newcommand{{\\MSevenSecNRL}}{{{sm['M7']['mean_security_nrl']:.4f}}}
\\newcommand{{\\MEightSecNRL}}{{{sm['M8']['mean_security_nrl']:.4f}}}
\\newcommand{{\\MSevenPrivNRL}}{{{sm['M7']['mean_privacy_nrl']:.4f}}}
\\newcommand{{\\MEightPrivNRL}}{{{sm['M8']['mean_privacy_nrl']:.4f}}}
\\newcommand{{\\MEightMSevenDiff}}{{{dm:.4f}}}
\\newcommand{{\\MEightMSevenSecDiff}}{{{sdm:.4f}}}
\\newcommand{{\\MEightMSevenSecDiffCI}}{{{fmt_ci(sdlo, sdhi)}}}
\\newcommand{{\\MEightMSevenPrivDiff}}{{{pdm:.4f}}}
\\newcommand{{\\MEightMSevenPrivDiffCI}}{{{fmt_ci(pdlo, pdhi)}}}
\\newcommand{{\\MEightMSevenDiffCI}}{{{fmt_ci(dlo, dhi)}}}
\\newcommand{{\\MEightMSevenDiffCIMethod}}{{paired nonparametric bootstrap percentile, B=5000, seed=20260717}}
\\newcommand{{\\MEightMSevenCohenD}}{{{d_cohen:.3f}}}
\\newcommand{{\\PairedPositiveCount}}{{{pos}}}
\\newcommand{{\\PairedNullCount}}{{{null}}}
\\newcommand{{\\PairedNegativeCount}}{{{neg}}}
\\newcommand{{\\PairedSecPositivePct}}{{{100.0 * sec_pos / n_pairs:.1f}}}
\\newcommand{{\\PairedPrivPositivePct}}{{{100.0 * priv_pos / n_pairs:.1f}}}
\\newcommand{{\\PairedPositivePct}}{{{100.0 * pos / n_pairs:.1f}}}
\\newcommand{{\\PairedNullPct}}{{{100.0 * null / n_pairs:.1f}}}
\\newcommand{{\\PairedNegativePct}}{{{100.0 * neg / n_pairs:.1f}}}
\\newcommand{{\\MSevenEduMean}}{{{sm['M7']['mean_edu_interventions']:.1f}}}
\\newcommand{{\\MFourEduMean}}{{{sm['M4']['mean_edu_interventions']:.1f}}}
\\newcommand{{\\MEightEduMean}}{{{sm['M8']['mean_edu_interventions']:.1f}}}
\\newcommand{{\\MEightAlertMean}}{{{sm['M8']['mean_alert_count']:.1f}}}
\\newcommand{{\\MSevenAlertMean}}{{{sm['M7']['mean_alert_count']:.1f}}}
\\newcommand{{\\ConvergenceHalfWidthNSelected}}{{{dhi - dm:.4f}}}
"""
  OUT_TEX.write_text(tex, encoding="utf-8")
  print(f"Wrote {OUT_SUMMARY}, {OUT_PAIRED}, {OUT_SIGNS}, {OUT_TABLE}, {OUT_TEX}")
  print(f"M7-M8 paired: mean={dm:.6f} CI=[{dlo:.6f},{dhi:.6f}] signs +{pos}/0={null}/-={neg}")
  print(f"M4 edu={sm['M4']['mean_edu_interventions']} M7 edu={sm['M7']['mean_edu_interventions']}")


if __name__ == "__main__":
  main()
