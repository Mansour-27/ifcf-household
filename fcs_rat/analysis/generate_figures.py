#!/usr/bin/env python3
"""Generate ablation and M8-M7 figures from results CSV."""

from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw" / "ablation_replications.csv"
FIG_DIR = ROOT / "figures"


def main() -> None:
  try:
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42
    mpl.rcParams["font.family"] = "DejaVu Sans"
  except ImportError:
    print("matplotlib required", file=sys.stderr)
    sys.exit(1)

  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_config: dict[str, list[float]] = defaultdict(list)
  paired_diff: list[float] = []
  alerts: dict[str, list[float]] = defaultdict(list)
  paired_rep: dict[int, dict] = defaultdict(dict)

  for r in rows:
    cfg = r["configuration"]
    by_config[cfg].append(float(r["residual_loss"]))
    alerts[cfg].append(float(r["alert_count"]))
    rep = int(r["replication_id"])
    paired_rep[rep][cfg] = float(r["residual_loss"])

  for rep, d in paired_rep.items():
    if "M7" in d and "M8" in d:
      paired_diff.append(d["M7"] - d["M8"])

  FIG_DIR.mkdir(parents=True, exist_ok=True)
  configs = [f"M{i}" for i in range(9)]
  means = [sum(by_config[c]) / len(by_config[c]) for c in configs if c in by_config]

  fig, ax = plt.subplots(figsize=(8, 4))
  ax.bar(configs[: len(means)], means, color="steelblue")
  ax.set_ylabel("Mean normalized residual loss")
  # Title omitted: Elsevier prefers captions outside the image area.
  fig.tight_layout()
  fig.savefig(FIG_DIR / "ablation_residual_loss.pdf")
  plt.close(fig)
  # ablation_residual_loss.pdf is a descriptive export only — NOT Figure_2.pdf
  # (main-text Figure_2 is the paired-trace TikZ diagram; paired-trace diagram lives with the manuscript sources
  # scripts/build_submission_figures.sh).

  fig, ax = plt.subplots(figsize=(6, 4))
  ax.hist(paired_diff, bins=25, color="darkorange", edgecolor="black")
  ax.axvline(sum(paired_diff) / len(paired_diff), color="red", linestyle="--", label="mean(M7-M8)")
  ax.set_xlabel("Paired difference in residual loss (M7 - M8)")
  ax.set_ylabel("Count")
  ax.legend()
  fig.tight_layout()
  fig.savefig(FIG_DIR / "M8_M7_difference_distribution.pdf")
  plt.close(fig)

  fig, ax = plt.subplots(figsize=(6, 4))
  m7_alerts = sum(alerts["M7"]) / len(alerts["M7"])
  m8_alerts = sum(alerts["M8"]) / len(alerts["M8"])
  m7_risk = sum(by_config["M7"]) / len(by_config["M7"])
  m8_risk = sum(by_config["M8"]) / len(by_config["M8"])
  ax.scatter([m7_alerts, m8_alerts], [m7_risk, m8_risk], s=120)
  for lbl, x, y in [("M7", m7_alerts, m7_risk), ("M8", m8_alerts, m8_risk)]:
    ax.annotate(lbl, (x, y), textcoords="offset points", xytext=(5, 5))
  ax.set_xlabel("Mean alert count")
  ax.set_ylabel("Mean residual loss")
  ax.set_title("Alert burden vs residual loss")
  fig.tight_layout()
  fig.savefig(FIG_DIR / "alert_burden_tradeoff.pdf")
  plt.close(fig)

  print(f"Wrote figures to {FIG_DIR}")


if __name__ == "__main__":
  main()
