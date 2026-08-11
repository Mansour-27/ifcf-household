#!/usr/bin/env python3
"""Summarize I0--I7 mechanism ablation and plot."""

from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "integration_mechanism_ablation.csv"
OUT = ROOT / "results" / "integration_mechanism_summary.csv"
FIG = ROOT / "figures" / "integration_mechanism_ablation.pdf"


def main() -> None:
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by = defaultdict(list)
  for r in rows:
    by[r["configuration"]].append(r)

  order = [f"I{i}" for i in range(8)]
  summary = []
  for cfg in order:
    xs = by[cfg]
    summary.append({
      "configuration": cfg,
      "N": len(xs),
      "mean_nrl": round(statistics.mean(float(x["residual_loss"]) for x in xs), 6),
      "mean_security_nrl": round(statistics.mean(float(x["security_nrl"]) for x in xs), 6),
      "mean_privacy_nrl": round(statistics.mean(float(x["privacy_nrl"]) for x in xs), 6),
      "mean_compromises": round(statistics.mean(float(x["compromise_count"]) for x in xs), 3),
      "mean_privacy_exposures": round(statistics.mean(float(x["privacy_exposure_count"]) for x in xs), 3),
      "mean_alerts": round(statistics.mean(float(x["alert_count"]) for x in xs), 3),
      "mean_edu": round(statistics.mean(float(x["education_intervention_count"]) for x in xs), 3),
      "mean_policy": round(statistics.mean(float(x["policy_change_count"]) for x in xs), 3),
      "mean_unnecessary_policy": round(
        statistics.mean(float(x["unnecessary_policy_change_count"]) for x in xs), 3
      ),
      "mechanism": xs[0].get("mechanism", ""),
    })

  with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=summary[0].keys())
    w.writeheader()
    w.writerows(summary)

  try:
    import matplotlib.pyplot as plt
  except ImportError:
    print("matplotlib missing", file=sys.stderr)
    return

  FIG.parent.mkdir(parents=True, exist_ok=True)
  labels = [s["configuration"] for s in summary]
  means = [s["mean_nrl"] for s in summary]
  fig, ax = plt.subplots(figsize=(8, 4))
  ax.bar(labels, means, color="steelblue")
  ax.axhline(means[0], color="gray", linestyle="--", label="I0 (=M7)")
  ax.set_ylabel("Mean normalized residual loss")
  ax.set_title("Integration-mechanism ablation (P1, N=500 paired)")
  ax.legend()
  fig.tight_layout()
  fig.savefig(FIG)
  plt.close(fig)
  print(f"Wrote {OUT} and {FIG}")
  for s in summary:
    print(s)


if __name__ == "__main__":
  main()
