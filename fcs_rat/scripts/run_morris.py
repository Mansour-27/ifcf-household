#!/usr/bin/env python3
"""Morris screening for paired M7−M8 NRL difference (primary) and secondary outcomes.

Design (documented):
  - k parameters (see PARAM_SPECS)
  - r=40 trajectories, p=6 levels
  - design seed = 424242
  - panel of N_PANEL=100 paired stress-test traces (seed_base=11000), reused at every point
  - same parameter vector for M7 and M8; common exogenous traces
  - outcomes averaged over the panel to reduce aleatory noise
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

DESIGN_SEED = 424242
N_TRAJECTORIES = 40
N_LEVELS = 6
N_PANEL = 100
SEED_BASE = 11000
PROFILE_ID = "P1"

# name, low, high, integer?
PARAM_SPECS: List[Tuple[str, float, float, bool]] = [
  ("attack_intensity", 0.6, 1.4, False),
  ("p_det", 0.55, 0.95, False),
  ("p_fp", 0.02, 0.20, False),
  ("p_auto_block", 0.40, 0.95, False),
  ("baseline_compliance_scale", 0.7, 1.3, False),
  ("baseline_susceptibility_scale", 0.7, 1.3, False),
  ("p_complete_base", 0.25, 0.85, False),
  ("eta_edu", 0.10, 0.45, False),
  ("delta_decay", 0.005, 0.06, False),
  ("cooldown_events", 3, 15, True),
  ("education_fatigue_coef", 0.0, 0.25, False),
  ("cross_member_relevance", 0.30, 1.00, False),
  ("p_enforce", 0.50, 0.95, False),
  ("integration_risk_threshold", 0.30, 0.80, False),
  ("integration_policy_boost", 0.0, 0.25, False),
  ("boost_duration_events", 2, 16, True),
  ("alert_fatigue_threshold", 2, 12, True),
]


def _levels(p: int) -> List[float]:
  return [i / (p - 1) for i in range(p)]


def sample_morris_trajectories(
  k: int, r: int, p: int, seed: int,
) -> List[List[List[float]]]:
  """Return r trajectories; each is a list of (k+1) points in [0,1]^k (unit cube)."""
  rng = random.Random(seed)
  levels = _levels(p)
  delta = p / (2.0 * (p - 1))
  trajs = []
  for _ in range(r):
    x = [rng.choice(levels) for _ in range(k)]
    # ensure room to step ±delta by clamping start
    for j in range(k):
      x[j] = min(1.0 - delta, max(0.0, x[j]))
      # snap to grid
      x[j] = min(levels, key=lambda lv: abs(lv - x[j]))
    order = list(range(k))
    rng.shuffle(order)
    points = [list(x)]
    for j in order:
      x = list(x)
      # step +delta if possible else -delta
      if x[j] + delta <= 1.0 + 1e-12:
        x[j] = min(1.0, x[j] + delta)
      else:
        x[j] = max(0.0, x[j] - delta)
      # snap
      x[j] = min(levels, key=lambda lv: abs(lv - x[j]))
      points.append(x)
    trajs.append(points)
  return trajs


def unit_to_params(u: List[float]) -> Dict[str, Any]:
  out = {}
  for i, (name, lo, hi, is_int) in enumerate(PARAM_SPECS):
    v = lo + u[i] * (hi - lo)
    out[name] = int(round(v)) if is_int else float(v)
  return out


def params_from_dict(d: Dict[str, Any]) -> SimulationParams:
  base = SimulationParams()
  return replace(base, **{k: d[k] for k in d if hasattr(base, k)})


def evaluate_point(
  pdict: Dict[str, Any],
  traces,
  profile,
) -> Dict[str, float]:
  params = params_from_dict(pdict)
  sim = HouseholdSimulator(params)
  diffs = []
  sec_diffs = []
  priv_diffs = []
  m8_nrl = []
  m8_sec = []
  m8_priv = []
  offered = []
  completed = []
  alerts = []
  unnec = []
  benign_blocks = []
  fatigue = []
  for k, trace in enumerate(traces):
    r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
    r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
    diffs.append(r7.residual_loss - r8.residual_loss)
    sec_diffs.append(r7.security_nrl - r8.security_nrl)
    priv_diffs.append(r7.privacy_nrl - r8.privacy_nrl)
    m8_nrl.append(r8.residual_loss)
    m8_sec.append(r8.security_nrl)
    m8_priv.append(r8.privacy_nrl)
    offered.append(r8.education_offered_count)
    completed.append(r8.education_completed_count)
    alerts.append(r8.alert_count)
    unnec.append(r8.unnecessary_policy_change_count)
    benign_blocks.append(r8.benign_action_block_count)
    fatigue.append(r8.mean_alert_fatigue)
  return {
    "paired_diff_M7_minus_M8": statistics.mean(diffs),
    "paired_sec_diff_M7_minus_M8": statistics.mean(sec_diffs),
    "paired_priv_diff_M7_minus_M8": statistics.mean(priv_diffs),
    "M8_nrl": statistics.mean(m8_nrl),
    "M8_security_nrl": statistics.mean(m8_sec),
    "M8_privacy_nrl": statistics.mean(m8_priv),
    "education_offered": statistics.mean(offered),
    "education_completed": statistics.mean(completed),
    "alert_burden": statistics.mean(alerts),
    "unnecessary_policy": statistics.mean(unnec),
    "benign_blocks": statistics.mean(benign_blocks),
    "fatigue": statistics.mean(fatigue),
  }


def elementary_effects(
  trajs: List[List[List[float]]],
  outcomes: List[List[Dict[str, float]]],
  outcome_key: str,
) -> Dict[str, Dict[str, float]]:
  """Compute mu, mu*, sigma per parameter for one outcome."""
  k = len(PARAM_SPECS)
  ees: List[List[float]] = [[] for _ in range(k)]
  for t_idx, points in enumerate(trajs):
    for step in range(k):
      a = points[step]
      b = points[step + 1]
      # which coordinate changed
      j = next(i for i in range(k) if abs(a[i] - b[i]) > 1e-12)
      delta = b[j] - a[j]
      ya = outcomes[t_idx][step][outcome_key]
      yb = outcomes[t_idx][step + 1][outcome_key]
      ees[j].append((yb - ya) / delta)
  result = {}
  for j, (name, _, _, _) in enumerate(PARAM_SPECS):
    ee = ees[j]
    mu = statistics.mean(ee)
    mu_star = statistics.mean(abs(x) for x in ee)
    sigma = statistics.stdev(ee) if len(ee) > 1 else 0.0
    result[name] = {"mu": mu, "mu_star": mu_star, "sigma": sigma, "n_ee": len(ee)}
  return result


def bootstrap_mu_star(
  trajs, outcomes, outcome_key: str, n_boot: int = 200, seed: int = 99,
) -> Dict[str, Tuple[float, float, float]]:
  """Bootstrap trajectories for mu* CI (percentile)."""
  rng = random.Random(seed)
  r = len(trajs)
  k = len(PARAM_SPECS)
  boots: Dict[str, List[float]] = {PARAM_SPECS[j][0]: [] for j in range(k)}
  for _ in range(n_boot):
    idx = [rng.randrange(r) for _ in range(r)]
    sub_trajs = [trajs[i] for i in idx]
    sub_out = [outcomes[i] for i in idx]
    ee = elementary_effects(sub_trajs, sub_out, outcome_key)
    for name, stats in ee.items():
      boots[name].append(stats["mu_star"])
  out = {}
  for name, vals in boots.items():
    vals = sorted(vals)
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals))]
    out[name] = (statistics.mean(vals), lo, hi)
  return out


def main() -> None:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")[PROFILE_ID]
  base = SimulationParams()
  traces = [
    generate_trace(
      SEED_BASE + i, PROFILE_ID, "combined",
      base.events_per_replication, base.horizon_time_units, len(profile.members),
    )
    for i in range(N_PANEL)
  ]

  k = len(PARAM_SPECS)
  trajs = sample_morris_trajectories(k, N_TRAJECTORIES, N_LEVELS, DESIGN_SEED)
  print(f"Morris: k={k}, r={N_TRAJECTORIES}, p={N_LEVELS}, panel={N_PANEL}")
  print(f"Points to evaluate: {N_TRAJECTORIES * (k + 1)}")

  # Evaluate all points
  outcomes: List[List[Dict[str, float]]] = []
  point_rows = []
  for t_idx, points in enumerate(trajs):
    row_outs = []
    for s_idx, u in enumerate(points):
      pdict = unit_to_params(u)
      y = evaluate_point(pdict, traces, profile)
      row_outs.append(y)
      point_rows.append({
        "trajectory": t_idx,
        "step": s_idx,
        **{f"u_{PARAM_SPECS[i][0]}": u[i] for i in range(k)},
        **pdict,
        **y,
      })
      print(
        f"  traj {t_idx + 1}/{N_TRAJECTORIES} step {s_idx + 1}/{k + 1} "
        f"diff={y['paired_diff_M7_minus_M8']:.5f}"
      )
    outcomes.append(row_outs)

  out_dir = ROOT / "results" / "morris"
  out_dir.mkdir(parents=True, exist_ok=True)
  with (out_dir / "morris_points.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=point_rows[0].keys())
    w.writeheader()
    w.writerows(point_rows)

  meta = {
    "design_seed": DESIGN_SEED,
    "r": N_TRAJECTORIES,
    "p": N_LEVELS,
    "n_panel": N_PANEL,
    "seed_base": SEED_BASE,
    "profile": PROFILE_ID,
    "parameters": [
      {"name": n, "low": lo, "high": hi, "integer": ii}
      for n, lo, hi, ii in PARAM_SPECS
    ],
  }
  (out_dir / "morris_design.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

  outcome_keys = [
    "paired_diff_M7_minus_M8",
    "paired_sec_diff_M7_minus_M8",
    "paired_priv_diff_M7_minus_M8",
    "M8_nrl",
    "M8_security_nrl",
    "M8_privacy_nrl",
    "education_offered",
    "education_completed",
    "alert_burden",
    "unnecessary_policy",
    "benign_blocks",
    "fatigue",
  ]
  summary_rows = []
  for ok in outcome_keys:
    ee = elementary_effects(trajs, outcomes, ok)
    boot = bootstrap_mu_star(trajs, outcomes, ok) if ok == "paired_diff_M7_minus_M8" else None
    for name, st in ee.items():
      row = {
        "outcome": ok,
        "parameter": name,
        "mu": round(st["mu"], 8),
        "mu_star": round(st["mu_star"], 8),
        "sigma": round(st["sigma"], 8),
      }
      if boot:
        bmean, blo, bhi = boot[name]
        row["mu_star_boot_mean"] = round(bmean, 8)
        row["mu_star_boot_lo"] = round(blo, 8)
        row["mu_star_boot_hi"] = round(bhi, 8)
      summary_rows.append(row)

  with (out_dir / "morris_effects.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sorted({k for r in summary_rows for k in r}))
    w.writeheader()
    w.writerows(summary_rows)

  # Rank primary outcome
  primary = [r for r in summary_rows if r["outcome"] == "paired_diff_M7_minus_M8"]
  primary.sort(key=lambda r: -r["mu_star"])
  lines = [
    "# Morris Screening Report",
    "",
    f"Design: r={N_TRAJECTORIES}, p={N_LEVELS}, k={k}, panel N={N_PANEL}, seed={DESIGN_SEED}.",
    "",
    "## Primary outcome: paired M7−M8 combined NRL (higher ⇒ larger |effect| on integration benefit)",
    "",
    "| Rank | Parameter | μ* | μ | σ | μ* 95% boot CI |",
    "|------|-----------|----|---|---|----------------|",
  ]
  for i, r in enumerate(primary, 1):
    ci = ""
    if "mu_star_boot_lo" in r:
      ci = f"[{r['mu_star_boot_lo']:.4f}, {r['mu_star_boot_hi']:.4f}]"
    lines.append(
      f"| {i} | `{r['parameter']}` | {r['mu_star']:.4f} | {r['mu']:.4f} | {r['sigma']:.4f} | {ci} |"
    )
  report = ROOT / "docs" / "MORRIS_SCREENING.md"
  report.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(f"Wrote {out_dir} and {report}")
  print("Top-5 primary μ*:")
  for r in primary[:5]:
    print(f"  {r['parameter']}: μ*={r['mu_star']:.4f}")


if __name__ == "__main__":
  main()
