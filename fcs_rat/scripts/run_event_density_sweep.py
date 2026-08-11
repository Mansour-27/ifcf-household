#!/usr/bin/env python3
"""Event-density sensitivity: fixed H=168, vary n_e; report CIs and null%."""

from __future__ import annotations

import csv
import random
import statistics
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

OUT_CSV = ROOT / "results" / "event_density_sweep.csv"
OUT_TEX = ROOT / "results" / "generated_event_density_table.tex"
# Keep old filename as alias for preflight compatibility during transition
OUT_TEX_ALIAS = ROOT / "results" / "generated_trace_length_table.tex"
N = 100
SEED_BASE = 4200
BOOT_SEED = 20260717
B = 2000
LENGTHS = [30, 60, 120, 240, 480]
H = 168.0


def boot_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def main() -> None:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  rows = []
  for n_e in LENGTHS:
    p = replace(SimulationParams(), events_per_replication=n_e, horizon_time_units=H)
    sim = HouseholdSimulator(p)
    diffs, sec_d, priv_d = [], [], []
    for k in range(N):
      seed = SEED_BASE + k
      trace = generate_trace(seed, "P1", "combined", n_e, H, len(profile.members))
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, trace)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, trace)
      diffs.append(r7.residual_loss - r8.residual_loss)
      sec_d.append(r7.security_nrl - r8.security_nrl)
      priv_d.append(r7.privacy_nrl - r8.privacy_nrl)
    dm, lo, hi = boot_ci(diffs)
    pos = sum(1 for d in diffs if d > 1e-12)
    neg = sum(1 for d in diffs if d < -1e-12)
    null = N - pos - neg
    if lo > 0:
      verdict = "benefit"
    elif hi < 0:
      verdict = "harm"
    else:
      verdict = "inconclusive"
    rows.append({
      "n_events": n_e,
      "H": H,
      "event_density": round(n_e / H, 4),
      "N": N,
      "mean_delta": round(dm, 6),
      "diff_boot_ci95_lo": round(lo, 6),
      "diff_boot_ci95_hi": round(hi, 6),
      "mean_sec_delta": round(statistics.mean(sec_d), 6),
      "mean_priv_delta": round(statistics.mean(priv_d), 6),
      "positive_pct": round(100.0 * pos / N, 1),
      "null_pct": round(100.0 * null / N, 1),
      "negative_pct": round(100.0 * neg / N, 1),
      "ci_class": verdict,
    })
    print(f"n_e={n_e}: Δ={dm:+.4f} CI=[{lo:+.4f},{hi:+.4f}] class={verdict}")

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  lines = [
    r"% Event-density sensitivity (fixed $H{=}168$; vary $n_e$)",
    r"\begin{tabular}{@{}rccccc@{}}",
    r"\toprule",
    r"$n_e$ & Density & Mean $\Delta$ & 95\% CI & $+\%$/0\%/$-\%$ & Class \\",
    r"\midrule",
  ]
  for r in rows:
    mark = r"\textit{ref}" if r["n_events"] == 120 else ""
    lines.append(
      f"{r['n_events']}{(' '+mark) if mark else ''} & {r['event_density']:.2f} & "
      f"{r['mean_delta']:+.4f} & $[{r['diff_boot_ci95_lo']:+.4f},{r['diff_boot_ci95_hi']:+.4f}]$ & "
      f"{r['positive_pct']:.0f}/{r['null_pct']:.0f}/{r['negative_pct']:.0f} & {r['ci_class']} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  text = "\n".join(lines) + "\n"
  OUT_TEX.write_text(text, encoding="utf-8")
  OUT_TEX_ALIAS.write_text(text, encoding="utf-8")
  print(f"Wrote {OUT_CSV}, {OUT_TEX}")


if __name__ == "__main__":
  main()
