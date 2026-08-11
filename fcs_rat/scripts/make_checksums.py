#!/usr/bin/env python3
"""Write SHA256SUMS for submission artifacts."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "SHA256SUMS"

GLOBS = [
  "results/raw/ablation_replications.csv",
  "results/weight_sweep.csv",
  "results/mechanism_ablation_N500.csv",
  "results/mechanism_ablation_N500_summary.csv",
  "results/profile_sweep_summary.csv",
  "results/morris/morris_points.csv",
  "results/morris/morris_effects.csv",
  "results/morris/morris_design.json",
  "results/generated_*.tex",
  "figures/*.pdf",
  "docs/*AUDIT*.md",
  "docs/MORRIS_*.md",
  "ARTIFACTS.md",
]


def files():
  seen = set()
  for g in GLOBS:
    for p in ROOT.glob(g):
      if p.is_file() and p not in seen:
        seen.add(p)
        yield p


def main() -> None:
  lines = []
  for p in sorted(files(), key=lambda x: str(x.relative_to(ROOT))):
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    lines.append(f"{h}  {p.relative_to(ROOT).as_posix()}")
  OUT.parent.mkdir(parents=True, exist_ok=True)
  OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(f"Wrote {OUT} ({len(lines)} files)")


if __name__ == "__main__":
  main()
