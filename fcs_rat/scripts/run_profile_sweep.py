#!/usr/bin/env python3
"""P1–P6 profile sweep: N=500 paired M7/M8 traces per profile."""

from __future__ import annotations

import csv
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

N = 500
SEED_BASE = 20000  # used for P2–P6 only
ABLATION_SEED_BASE = 42  # P1 reuses primary ablation seeds 42..541
PROFILES = ["P1", "P2", "P3", "P4", "P5", "P6"]
ABLATION_CSV = ROOT / "results" / "raw" / "ablation_replications.csv"


def mean_ci(vals: list[float], z: float = 1.96):
  m = statistics.mean(vals)
  if len(vals) < 2:
    return m, m, m
  sd = statistics.stdev(vals)
  hw = z * sd / math.sqrt(len(vals))
  return m, m - hw, m + hw


def bootstrap_mean_ci(vals: list[float], n_boot: int = 2000, seed: int = 7):
  """Paired nonparametric bootstrap percentile CI for the mean difference."""
  import random
  rng = random.Random(seed)
  n = len(vals)
  means = []
  for _ in range(n_boot):
    sample = [vals[rng.randrange(n)] for _ in range(n)]
    means.append(statistics.mean(sample))
  means.sort()
  lo = means[int(0.025 * n_boot)]
  hi = means[int(0.975 * n_boot)]
  return statistics.mean(vals), lo, hi


def _pairs_from_ablation() -> list[dict]:
  """Reuse exact primary P1 M7/M8 rows (seed_base=42)."""
  rows = list(csv.DictReader(ABLATION_CSV.open(encoding="utf-8")))
  by_rep: dict[int, dict] = {}
  for r in rows:
    if r["household_profile"] != "P1" or r["configuration"] not in ("M7", "M8"):
      continue
    by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r
  out = []
  for k, d in sorted(by_rep.items()):
    r7, r8 = d["M7"], d["M8"]
    diff = float(r7["residual_loss"]) - float(r8["residual_loss"])
    if abs(diff) < 1e-12:
      sign = "null"
    elif diff > 0:
      sign = "positive"
    else:
      sign = "negative"
    out.append({
      "profile": "P1",
      "replication_id": k,
      "seed": int(r7["seed"]),
      "source": "primary_ablation",
      "M7_nrl": float(r7["residual_loss"]),
      "M8_nrl": float(r8["residual_loss"]),
      "paired_diff": diff,
      "sign": sign,
      "M7_sec": float(r7["security_nrl"]),
      "M8_sec": float(r8["security_nrl"]),
      "M7_priv": float(r7["privacy_nrl"]),
      "M8_priv": float(r8["privacy_nrl"]),
      "M7_completed": float(r7["education_completed_count"]),
      "M8_completed": float(r8["education_completed_count"]),
      "M7_offered": float(r7["education_offered_count"]),
      "M8_offered": float(r8["education_offered_count"]),
      "M7_alerts": float(r7["alert_count"]),
      "M8_alerts": float(r8["alert_count"]),
      "M8_unnecessary_policy": float(r8["unnecessary_policy_change_count"]),
      "M7_fatigue": float(r7["mean_alert_fatigue"]),
      "M8_fatigue": float(r8["mean_alert_fatigue"]),
      "M7_final_L": float(r7["final_learning_state"]),
      "M8_final_L": float(r8["final_learning_state"]),
    })
  return out


def main() -> None:
  params = SimulationParams()
  sim = HouseholdSimulator(params)
  profiles = load_household_profiles(ROOT / "config" / "household_profiles.json")
  raw_rows = []
  summary = []

  for pid in PROFILES:
    profile = profiles[pid]
    if pid == "P1":
      if not ABLATION_CSV.exists():
        raise SystemExit(f"Missing primary ablation CSV for P1 reuse: {ABLATION_CSV}")
      pairs = _pairs_from_ablation()
      raw_rows.extend(pairs)
      source = "primary_ablation_seed_base_42"
    else:
      pairs = []
      for k in range(N):
        seed = SEED_BASE + PROFILES.index(pid) * 1000 + k
        trace = generate_trace(
          seed, pid, "combined",
          params.events_per_replication, params.horizon_time_units, len(profile.members),
        )
        r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
        r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
        diff = r7.residual_loss - r8.residual_loss
        if abs(diff) < 1e-12:
          sign = "null"
        elif diff > 0:
          sign = "positive"
        else:
          sign = "negative"
        row = {
          "profile": pid,
          "replication_id": k,
          "seed": seed,
          "source": "profile_sweep",
          "M7_nrl": r7.residual_loss,
          "M8_nrl": r8.residual_loss,
          "paired_diff": diff,
          "sign": sign,
          "M7_sec": r7.security_nrl,
          "M8_sec": r8.security_nrl,
          "M7_priv": r7.privacy_nrl,
          "M8_priv": r8.privacy_nrl,
          "M7_completed": r7.education_completed_count,
          "M8_completed": r8.education_completed_count,
          "M7_offered": r7.education_offered_count,
          "M8_offered": r8.education_offered_count,
          "M7_alerts": r7.alert_count,
          "M8_alerts": r8.alert_count,
          "M8_unnecessary_policy": r8.unnecessary_policy_change_count,
          "M7_fatigue": r7.mean_alert_fatigue,
          "M8_fatigue": r8.mean_alert_fatigue,
          "M7_final_L": r7.final_learning_state,
          "M8_final_L": r8.final_learning_state,
        }
        pairs.append(row)
        raw_rows.append(row)
      source = f"profile_sweep_seed_base_{SEED_BASE}"

    diffs = [r["paired_diff"] for r in pairs]
    pos = sum(1 for r in pairs if r["sign"] == "positive")
    null = sum(1 for r in pairs if r["sign"] == "null")
    neg = sum(1 for r in pairs if r["sign"] == "negative")
    dm, dlo, dhi = bootstrap_mean_ci(diffs)
    m7m = statistics.mean(r["M7_nrl"] for r in pairs)
    m8m = statistics.mean(r["M8_nrl"] for r in pairs)
    rel = (dm / m7m * 100.0) if m7m > 1e-12 else float("nan")
    sec_dm = statistics.mean(r["M7_sec"] - r["M8_sec"] for r in pairs)
    priv_dm = statistics.mean(r["M7_priv"] - r["M8_priv"] for r in pairs)
    summary.append({
      "profile": pid,
      "source": source,
      "M7_nrl": round(m7m, 6),
      "M8_nrl": round(m8m, 6),
      "M7_minus_M8": round(dm, 6),
      "diff_boot_ci95_lo": round(dlo, 6),
      "diff_boot_ci95_hi": round(dhi, 6),
      "ci_excludes_zero": "yes" if (dhi < 0 or dlo > 0) else "no",
      "relative_reduction_pct": round(rel, 2),
      "positive_pct": round(100.0 * pos / len(pairs), 1),
      "null_pct": round(100.0 * null / len(pairs), 1),
      "negative_pct": round(100.0 * neg / len(pairs), 1),
      "sec_diff_M7_minus_M8": round(sec_dm, 6),
      "priv_diff_M7_minus_M8": round(priv_dm, 6),
      "M7_alerts": round(statistics.mean(r["M7_alerts"] for r in pairs), 2),
      "M8_alerts": round(statistics.mean(r["M8_alerts"] for r in pairs), 2),
      "M7_completed": round(statistics.mean(r["M7_completed"] for r in pairs), 2),
      "M8_completed": round(statistics.mean(r["M8_completed"] for r in pairs), 2),
      "M7_offered": round(statistics.mean(r["M7_offered"] for r in pairs), 2),
      "M8_offered": round(statistics.mean(r["M8_offered"] for r in pairs), 2),
      "M8_unnecessary_policies": round(statistics.mean(r["M8_unnecessary_policy"] for r in pairs), 3),
      "M8_fatigue": round(statistics.mean(r["M8_fatigue"] for r in pairs), 4),
      "M8_final_L": round(statistics.mean(r["M8_final_L"] for r in pairs), 4),
      "composition": profile.name,
      "N": len(pairs),
      "bootstrap": "paired nonparametric percentile CI, B=2000, seed=7",
    })
    print(
      f"{pid}: M7={m7m:.4f} M8={m8m:.4f} Δ={dm:.4f} [{dlo:.4f},{dhi:.4f}] "
      f"+{pos}/0{null}/-{neg} source={source}"
    )

  out_raw = ROOT / "results" / "profile_sweep_raw.csv"
  out_sum = ROOT / "results" / "profile_sweep_summary.csv"
  with out_raw.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=raw_rows[0].keys())
    w.writeheader()
    w.writerows(raw_rows)
  with out_sum.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=summary[0].keys())
    w.writeheader()
    w.writerows(summary)
  print(f"Wrote {out_raw} and {out_sum}")


if __name__ == "__main__":
  main()
