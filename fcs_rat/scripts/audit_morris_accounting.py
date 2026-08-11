#!/usr/bin/env python3
"""Account for Morris trajectories and write MORRIS_RUN_ACCOUNTING.md."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTS = ROOT / "results" / "morris" / "morris_points.csv"
DESIGN = ROOT / "results" / "morris" / "morris_design.json"
DOC = ROOT / "docs" / "MORRIS_RUN_ACCOUNTING.md"


def main() -> None:
  design = json.loads(DESIGN.read_text(encoding="utf-8"))
  rows = list(csv.DictReader(POINTS.open(encoding="utf-8")))
  traj_ids = sorted({int(r["trajectory"]) for r in rows})
  steps = Counter(int(r["trajectory"]) for r in rows)
  k = len(design["parameters"])
  r_design = int(design["r"])
  r_eff = len(traj_ids)
  n_panel = int(design["n_panel"])
  points_per_traj = k + 1
  total_points = r_eff * points_per_traj
  # Each point: M7 + M8 for each panel seed
  paired_sims = total_points * n_panel * 2
  ee_per_traj = k
  total_ee = r_eff * ee_per_traj

  expected_steps = {t: points_per_traj for t in traj_ids}
  incomplete = {t: steps[t] for t in traj_ids if steps[t] != points_per_traj}

  # Progress-log clarification: old print used traj {t}/{r-1} so last line was 39/39
  explanation = (
    "All designed trajectories are present. The earlier log line `traj 39/39` used "
    "0-based indexing (`t_idx` / `N_TRAJECTORIES-1`) and does **not** mean a trajectory "
    "was missing. The run evaluates trajectories `0..39` inclusive ⇒ $r=40$."
    if r_eff == r_design and not incomplete else
    "Effective trajectory count differs from design; report $r_{\\mathrm{eff}}$ consistently."
  )

  lines = [
    "# Morris Run Accounting",
    "",
    "## Design",
    "",
    f"- Design seed: `{design['design_seed']}`",
    f"- Planned trajectories $r$: **{r_design}**",
    f"- Levels $p$: **{design['p']}**",
    f"- Parameters $k$: **{k}**",
    f"- Points per trajectory: $k+1$ = **{points_per_traj}**",
    f"- Elementary effects per trajectory: $k$ = **{ee_per_traj}**",
    f"- Panel size $N_{{\\mathrm{{panel}}}}$: **{n_panel}** (seed_base={design['seed_base']})",
    f"- Profile: **{design['profile']}**",
    "",
    "## Observed raw output (`morris_points.csv`)",
    "",
    f"- Unique trajectory IDs: **{r_eff}** → `{traj_ids[0]}` … `{traj_ids[-1]}`",
    f"- Incomplete trajectories: **{len(incomplete)}**" + (f" → {incomplete}" if incomplete else ""),
    f"- Total parameter points evaluated: **{total_points}** (= $r_{{\\mathrm{{eff}}}}\\times(k+1)$)",
    f"- Total elementary effects (all parameters): **{total_ee}**",
    f"- Total paired simulations (M7+M8 over panel): **{paired_sims}** "
    f"(= points × panel × 2)",
    "",
    "## $r=39$ vs $r=40$",
    "",
    explanation,
    "",
    f"**Report in manuscript, captions, tables, and bootstrap:** $r={r_eff}$.",
    "",
    "## Bootstrap",
    "",
    "Percentile bootstrap resamples **trajectories** with replacement ($B=200$ in "
    "`run_morris.py`), recomputing $\\mu^\\star$ on each resample.",
    "",
  ]
  DOC.write_text("\n".join(lines), encoding="utf-8")
  print(f"Wrote {DOC} (r_eff={r_eff}, incomplete={len(incomplete)})")


if __name__ == "__main__":
  main()
