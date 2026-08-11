#!/usr/bin/env python3
"""Education fatigue/eta tipping surface + completion-form robustness (targeted)."""

from __future__ import annotations

import csv
import math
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
from src.engine.integration import MECHANISM_CONFIGS
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

N = 200
SEED_BASE = 9100
BOOT_SEED = 20260722
B = 2000
FATIGUE = [0.0, 0.04, 0.08, 0.12, 0.16]
ETA = [0.10, 0.35, 0.60, 0.85, 1.00]
FORMS = ["linear", "saturating", "exponential"]
OUT_SURFACE = ROOT / "results" / "education_tipping_surface.csv"
OUT_FORM = ROOT / "results" / "education_model_form_robustness.csv"
OUT_DOC = ROOT / "docs" / "EDUCATION_MODEL_FORM_AUDIT.md"
FIG_DIR = ROOT / "figures"


def boot_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def classify(lo, hi):
  if lo > 0:
    return "benefit"
  if hi < 0:
    return "harm"
  return "inconclusive"


def sign_counts(diffs):
  pos = sum(1 for d in diffs if d > 1e-12)
  neg = sum(1 for d in diffs if d < -1e-12)
  null = len(diffs) - pos - neg
  return pos, null, neg


def run_panel(sim_i0, sim_ix, profile, traces, label_prefix=""):
  d_comb, d_sec, d_priv = [], [], []
  m7_comb, m8_comb = [], []
  comps, offers, comps_done, queue_full, fatigue = [], [], [], [], []
  for k, tr in enumerate(traces):
    r0 = sim_i0.run_replication(k, CONFIGURATIONS["M7"], profile, tr)
    rx = sim_ix.run_replication(k, CONFIGURATIONS["M8"], profile, tr)
    m7_comb.append(r0.residual_loss)
    m8_comb.append(rx.residual_loss)
    d_comb.append(r0.residual_loss - rx.residual_loss)
    d_sec.append(r0.security_nrl - rx.security_nrl)
    d_priv.append(r0.privacy_nrl - rx.privacy_nrl)
    comps.append(rx.compromise_count - r0.compromise_count)
    offers.append(rx.education_offered_count)
    comps_done.append(rx.education_completed_count)
    queue_full.append(rx.education_queue_full_suppressed_count)
    fatigue.append(rx.mean_alert_fatigue)
  cm, clo, chi = boot_ci(d_comb, seed=BOOT_SEED + hash(label_prefix) % 10000)
  sm, slo, shi = boot_ci(d_sec, seed=BOOT_SEED + 11 + hash(label_prefix) % 10000)
  pm, plo, phi = boot_ci(d_priv, seed=BOOT_SEED + 17 + hash(label_prefix) % 10000)
  pos, null, neg = sign_counts(d_comb)
  return {
    "mean_M7_comb": round(statistics.mean(m7_comb), 6),
    "mean_M8_comb": round(statistics.mean(m8_comb), 6),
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
    "mean_compromise_diff": round(statistics.mean(comps), 4),
    "mean_offers_M8": round(statistics.mean(offers), 3),
    "mean_completed_M8": round(statistics.mean(comps_done), 3),
    "mean_queue_full_supp": round(statistics.mean(queue_full), 3),
    "mean_fatigue_M8": round(statistics.mean(fatigue), 4),
    "pos_pct": round(100.0 * pos / N, 1),
    "null_pct": round(100.0 * null / N, 1),
    "neg_pct": round(100.0 * neg / N, 1),
  }


def main():
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  traces = [
    generate_trace(SEED_BASE + i, "P1", "combined", 120, 168.0, len(profile.members))
    for i in range(N)
  ]
  mech_i3 = MECHANISM_CONFIGS["I3"]
  surface_rows = []
  for beta in FATIGUE:
    for eta in ETA:
      p = replace(
        SimulationParams(),
        education_fatigue_coef=beta,
        cross_member_eta_scale=eta,
        completion_fatigue_form="linear",
      )
      sim0 = HouseholdSimulator(p)
      sim8 = HouseholdSimulator(p)  # full M8
      sim_i3 = HouseholdSimulator(p, mechanisms=mech_i3)
      row_m8 = run_panel(sim0, sim8, profile, traces, f"m8-{beta}-{eta}")
      row_i3 = run_panel(sim0, sim_i3, profile, traces, f"i3-{beta}-{eta}")
      surface_rows.append({
        "contrast": "M8_vs_M7",
        "education_fatigue_coef": beta,
        "eta_cross": eta,
        "form": "linear",
        "N": N,
        **row_m8,
      })
      surface_rows.append({
        "contrast": "I3_vs_M7",
        "education_fatigue_coef": beta,
        "eta_cross": eta,
        "form": "linear",
        "N": N,
        **row_i3,
      })
      print(f"surface beta={beta} eta={eta} M8={row_m8['comb_class']} I3={row_i3['comb_class']}")

  with OUT_SURFACE.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=surface_rows[0].keys())
    w.writeheader()
    w.writerows(surface_rows)

  # Boundary relevance cases at baseline fatigue/eta
  form_rows = []
  for form in FORMS:
    for rel in [0.30, 0.70, 1.0]:
      p = replace(
        SimulationParams(),
        completion_fatigue_form=form,
        cross_member_relevance=rel,
      )
      sim0 = HouseholdSimulator(p)
      sim8 = HouseholdSimulator(p)
      sim_i3 = HouseholdSimulator(p, mechanisms=mech_i3)
      r8 = run_panel(sim0, sim8, profile, traces, f"form8-{form}-{rel}")
      r3 = run_panel(sim0, sim_i3, profile, traces, f"form3-{form}-{rel}")
      form_rows.append({"contrast": "M8_vs_M7", "form": form, "cross_member_relevance": rel, "N": N, **r8})
      form_rows.append({"contrast": "I3_vs_M7", "form": form, "cross_member_relevance": rel, "N": N, **r3})
      print(f"form={form} rel={rel} M8={r8['comb_class']} I3={r3['comb_class']}")

  with OUT_FORM.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=form_rows[0].keys())
    w.writeheader()
    w.writerows(form_rows)

  # Figures
  try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    import numpy as np
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42

    # Heatmap: I3 vs M7 tipping surface (Δ = NRL(M7)−NRL(I3); positive favors I3)
    i3 = [r for r in surface_rows if r["contrast"] == "I3_vs_M7"]
    Z = np.zeros((len(FATIGUE), len(ETA)))
    for r in i3:
      i = FATIGUE.index(r["education_fatigue_coef"])
      j = ETA.index(r["eta_cross"])
      Z[i, j] = r["mean_comb_delta"]
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    im = ax.imshow(Z, origin="lower", aspect="auto", cmap="RdBu")
    ax.set_xticks(range(len(ETA)))
    ax.set_xticklabels(ETA)
    ax.set_yticks(range(len(FATIGUE)))
    ax.set_yticklabels(FATIGUE)
    ax.set_xlabel(r"$\eta_{\mathrm{cross}}$")
    ax.set_ylabel(r"education fatigue coef $\beta_F$")
    ax.set_title("M7−I3 combined Δ (positive favors I3); N=200 pairs")
    fig.colorbar(im, ax=ax, fraction=0.046)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "education_tipping_surface.pdf")
    plt.close(fig)

    # Form comparison at baseline relevance
    base = [r for r in form_rows if r["contrast"] == "M8_vs_M7" and r["cross_member_relevance"] == 0.7]
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    xs = list(range(len(base)))
    means = [r["mean_comb_delta"] for r in base]
    lo = [r["comb_ci_lo"] for r in base]
    hi = [r["comb_ci_hi"] for r in base]
    ax.errorbar(xs, means, yerr=[[m - l for m, l in zip(means, lo)], [h - m for m, h in zip(means, hi)]], fmt="o")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_xticks(xs)
    ax.set_xticklabels([r["form"] for r in base])
    ax.set_ylabel(r"Paired $\Delta$ (pos favors M8)")
    ax.set_title("Completion fatigue forms: M7−M8 Δ (M8 vs M7; relevance=0.7)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "education_model_form_comparison.pdf")
    plt.close(fig)
  except Exception as e:
    print("Figure generation skipped:", e)

  # Audit doc
  tip = [r for r in surface_rows if r["contrast"] == "I3_vs_M7"]
  harm = sum(1 for r in tip if r["comb_class"] == "harm")
  bene = sum(1 for r in tip if r["comb_class"] == "benefit")
  incon = sum(1 for r in tip if r["comb_class"] == "inconclusive")
  form_agree = all(
    (r["comb_class"] == form_rows[0]["comb_class"] or form_rows[0]["comb_class"] == "inconclusive")
    for r in form_rows if r["contrast"] == "M8_vs_M7" and r["cross_member_relevance"] == 0.7
  )
  lines = [
    "# Education model-form and tipping-point audit",
    "",
    f"Panel: N={N}, seed_base={SEED_BASE}, H=168, n_e=120, profile P1.",
    "Default completion form remains `linear` for all primary manuscript tables.",
    "",
    "## Structural note",
    "Direct I3 burden is partly structural under queue competition and η_cross<1.",
    "This audit maps where I3/M8 combined Δ is benefit / harm / inconclusive under paired CIs.",
    "",
    f"## Linear surface (I3 vs M7): benefit={bene}, inconclusive={incon}, harm={harm} of {len(tip)} cells",
    "",
    "## Functional forms",
    "Compared linear / saturating / exponential at zero-fatigue baseline match.",
    "Purpose: check qualitative persistence, not select the form that favours M8.",
    "",
    f"Baseline-relevance M8 form rows: {[ (r['form'], r['comb_class'], r['mean_comb_delta']) for r in form_rows if r['contrast']=='M8_vs_M7' and r['cross_member_relevance']==0.7 ]}",
    "",
    "Artifacts:",
    f"- `{OUT_SURFACE}`",
    f"- `{OUT_FORM}`",
    "- `figures/education_tipping_surface.pdf`",
    "- `figures/education_model_form_comparison.pdf`",
  ]
  OUT_DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(f"Wrote {OUT_SURFACE}, {OUT_FORM}, {OUT_DOC}")


if __name__ == "__main__":
  main()
