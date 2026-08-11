#!/usr/bin/env python3
"""Workload-size × interval (H) factorial to disentangle density and workload."""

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

N = 200
SEED_BASE = 9200
BOOT_SEED = 20260722
B = 2000
N_E = [60, 120, 240]
H_VALS = [84.0, 168.0, 336.0]
OUT_CSV = ROOT / "results" / "workload_interval_factorial.csv"
OUT_DOC = ROOT / "docs" / "WORKLOAD_DENSITY_DISENTANGLEMENT.md"
FIG = ROOT / "figures" / "workload_interval_heatmap.pdf"


def boot_ci(diffs, seed=BOOT_SEED):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(B)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * B)], means[int(0.975 * B)]


def classify(lo, hi):
  if lo > 0:
    return "benefit"
  if hi < 0:
    return "harm"
  return "inconclusive"


def main():
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  rows = []
  for n_e in N_E:
    for H in H_VALS:
      p = replace(SimulationParams(), events_per_replication=n_e, horizon_time_units=H)
      sim = HouseholdSimulator(p)
      d_c, d_s, d_p = [], [], []
      offers, fat, comps, expos = [], [], [], []
      bsec, bpriv = [], []
      dens = n_e / H
      for k in range(N):
        seed = SEED_BASE + k
        tr = generate_trace(seed, "P1", "combined", n_e, H, len(profile.members))
        r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, tr)
        r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, tr)
        assert abs(r7.security_potential_loss - r8.security_potential_loss) < 1e-9
        assert abs(r7.privacy_potential_loss - r8.privacy_potential_loss) < 1e-9
        d_c.append(r7.residual_loss - r8.residual_loss)
        d_s.append(r7.security_nrl - r8.security_nrl)
        d_p.append(r7.privacy_nrl - r8.privacy_nrl)
        offers.append(r8.education_offered_count - r7.education_offered_count)
        fat.append(r8.mean_alert_fatigue - r7.mean_alert_fatigue)
        comps.append(r7.compromise_count - r8.compromise_count)
        expos.append(r7.privacy_exposure_count - r8.privacy_exposure_count)
        bsec.append(r7.security_potential_loss)
        bpriv.append(r7.privacy_potential_loss)
      cm, clo, chi = boot_ci(d_c, seed=BOOT_SEED + n_e + int(H))
      sm, slo, shi = boot_ci(d_s, seed=BOOT_SEED + 3 + n_e)
      pm, plo, phi = boot_ci(d_p, seed=BOOT_SEED + 5 + int(H))
      pos = sum(1 for d in d_c if d > 1e-12)
      neg = sum(1 for d in d_c if d < -1e-12)
      null = N - pos - neg
      rows.append({
        "n_events": n_e,
        "H": H,
        "event_density": round(dens, 4),
        "constant_density_diagonal": abs(dens - 120 / 168) < 1e-3,
        "N": N,
        "mean_comb_delta": round(cm, 6),
        "comb_ci_lo": round(clo, 6),
        "comb_ci_hi": round(chi, 6),
        "comb_class": classify(clo, chi),
        "mean_sec_delta": round(sm, 6),
        "sec_ci_lo": round(slo, 6),
        "sec_ci_hi": round(shi, 6),
        "mean_priv_delta": round(pm, 6),
        "priv_ci_lo": round(plo, 6),
        "priv_ci_hi": round(phi, 6),
        "mean_compromise_delta": round(statistics.mean(comps), 4),
        "mean_exposure_delta": round(statistics.mean(expos), 4),
        "mean_offer_delta": round(statistics.mean(offers), 3),
        "mean_fatigue_delta": round(statistics.mean(fat), 4),
        "mean_B_sec": round(statistics.mean(bsec), 4),
        "mean_B_priv": round(statistics.mean(bpriv), 4),
        "pos_pct": round(100.0 * pos / N, 1),
        "null_pct": round(100.0 * null / N, 1),
        "neg_pct": round(100.0 * neg / N, 1),
      })
      print(f"n_e={n_e} H={H} dens={dens:.3f} class={rows[-1]['comb_class']} Δ={cm:+.4f}")

  with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    import numpy as np
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42
    Z = np.zeros((len(N_E), len(H_VALS)))
    for r in rows:
      i = N_E.index(r["n_events"])
      j = H_VALS.index(r["H"])
      Z[i, j] = r["mean_comb_delta"]
    fig, ax = plt.subplots(figsize=(6.8, 4.6))
    im = ax.imshow(Z, origin="lower", aspect="auto", cmap="RdBu")
    ax.set_xticks(range(len(H_VALS)))
    ax.set_xticklabels([str(int(h)) for h in H_VALS])
    ax.set_yticks(range(len(N_E)))
    ax.set_yticklabels(N_E)
    ax.set_xlabel("H (interval length)")
    ax.set_ylabel(r"$n_e$ (event count)")
    ax.set_title(r"Workload$\times$interval: M7$-$M8 mean combined $\Delta$ (pos favors M8)")
    fig.colorbar(im, ax=ax, fraction=0.046)
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG)
    plt.close(fig)
  except Exception as e:
    print("figure skip", e)

  fixed_h = [r for r in rows if r["H"] == 168.0]
  fixed_ne = [r for r in rows if r["n_events"] == 120]
  diag = [r for r in rows if r["constant_density_diagonal"]]
  doc = [
    "# Workload size vs event spacing disentanglement",
    "",
    f"Design: n_e ∈ {N_E}, H ∈ {H_VALS}, N={N} paired traces/cell, seed_base={SEED_BASE}.",
    "Denominator identity B_sec, B_priv asserted equal for every M7/M8 pair.",
    "",
    "## Interpretive axes",
    "1. Fixed H=168, vary n_e: workload-size (and density) confound — reproduces prior fixed-H sweep pattern.",
    "2. Fixed n_e=120, vary H: spacing/density at constant total events.",
    "3. Constant-density diagonal (60/84, 120/168, 240/336): scale horizon with count.",
    "",
    "### Fixed H=168",
    str([(r["n_events"], r["comb_class"], r["mean_comb_delta"]) for r in fixed_h]),
    "",
    "### Fixed n_e=120",
    str([(r["H"], r["comb_class"], r["mean_comb_delta"]) for r in fixed_ne]),
    "",
    "### Constant-density diagonal",
    str([(r["n_events"], r["H"], r["comb_class"], r["mean_comb_delta"]) for r in diag]),
    "",
    "Do **not** describe the legacy fixed-H-only sweep as a pure density experiment.",
    f"Artifacts: `{OUT_CSV}`, `{FIG}`.",
  ]
  OUT_DOC.write_text("\n".join(doc) + "\n", encoding="utf-8")
  print("Wrote", OUT_CSV, OUT_DOC)


if __name__ == "__main__":
  main()
