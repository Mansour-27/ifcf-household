#!/usr/bin/env python3
"""Generate Supplementary Material S1 tables S4--S9 from stored results."""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "results"  # local results only
OUT_DIR = PAPER / "results"
BOOT_SEED = 20260717
B = 5000


def write_tex(name: str, lines: list[str]) -> Path:
  OUT_DIR.mkdir(parents=True, exist_ok=True)
  path = OUT_DIR / name
  path.write_text("\n".join(lines) + "\n", encoding="utf-8")
  # Mirror into fcs_rat/results for sync
  mirror = ROOT / "results" / name
  if mirror.parent.exists():
    mirror.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
  return path


def boot_ci(diffs, seed=BOOT_SEED, n_boot=B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def potentials(row: dict) -> tuple[float, float]:
  """Recover B^sec, B^priv from A / component NRL (identical across M7/M8 on shared traces)."""
  ls = float(row["security_realized_loss"])
  lp = float(row["privacy_realized_loss"])
  sec_nrl = float(row["security_nrl"])
  priv_nrl = float(row["privacy_nrl"])
  b_sec = (ls / sec_nrl) if sec_nrl > 1e-12 else 0.0
  b_priv = (lp / priv_nrl) if priv_nrl > 1e-12 else 0.0
  return b_sec, b_priv


def rational_nrl(row: dict, w_s: float) -> float:
  """Exact rational combined NRL at weight w_s (Eq. 12).

  Delegates to run_weight_sweep.component_nrl: stored engine values at
  w_s in {0, 0.5, 1}; elsewhere exact B_sec/B_priv from
  results/derived/exact_potentials_from_traces.csv.
  """
  sys.path.insert(0, str(ROOT / "scripts"))
  from run_weight_sweep import component_nrl
  return component_nrl(row, w_s)


def rational_nrl_reconstructed(row: dict, w_s: float) -> float:
  """Phase-2 reconstructed estimator (audit only)."""
  sys.path.insert(0, str(ROOT / "scripts"))
  from run_weight_sweep import component_nrl_reconstructed
  return component_nrl_reconstructed(row, w_s)


def rational_nrl_unrescaled(row: dict, w_s: float) -> float:
  """Pre-Phase-2 unrescaled-recovery estimator (audit only)."""
  a_sec = float(row["security_realized_loss"])
  a_priv = float(row["privacy_realized_loss"])
  b_sec, b_priv = potentials(row)
  w_p = 1.0 - w_s
  num = w_s * a_sec + w_p * a_priv
  den = w_s * b_sec + w_p * b_priv
  return (num / den) if den > 1e-12 else 0.0


def main() -> int:
  # --- S4: Education tipping (I3 vs M7) ---
  tip = ROOT / "results" / "education_tipping_surface.csv"
  rows_i3 = [r for r in csv.DictReader(tip.open(encoding="utf-8")) if r["contrast"] == "I3_vs_M7"]
  lines = [
    "% Table S4: I3 vs M7; Delta_I3 = NRL(M7)-NRL(I3); positive favors I3",
    r"\begin{tabular}{@{}rrrrrrl@{}}",
    r"\toprule",
    r"$\beta_F$ & $\eta_{\mathrm{cross}}$ & Comb.\ $\Delta_{\mathrm{I3}}$ & Sec.\ $\Delta_{\mathrm{I3}}$ & Priv.\ $\Delta_{\mathrm{I3}}$ & 95\% CI & Class \\",
    r"\midrule",
  ]
  for r in rows_i3:
    lines.append(
      f"{float(r['education_fatigue_coef']):.2f} & {float(r['eta_cross']):.2f} & "
      f"{float(r['mean_comb_delta']):+.4f} & {float(r['mean_sec_delta']):+.4f} & "
      f"{float(r['mean_priv_delta']):+.4f} & "
      f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & "
      f"{r['comb_class']} \\\\"
    )
  lines += [r"\bottomrule", r"\end{tabular}"]
  write_tex("generated_supp_table_S4_education_tipping.tex", lines)

  # --- S5: Completion-fatigue forms (exactly 8 columns) ---
  form_path = ROOT / "results" / "education_model_form_robustness.csv"
  eq = {
    "linear": r"$p_0-\beta_F F-0.05Q+\beta_R\mathbf{1}_{\mathrm{target}}$",
    "saturating": r"$p_0/(1+\beta_F F+0.05Q)+\beta_R\mathbf{1}_{\mathrm{target}}$",
    "exponential": r"$p_0\exp(-\beta_F F-0.05Q)+\beta_R\mathbf{1}_{\mathrm{target}}$",
  }
  ref_m7 = None
  abl = ROOT / "results" / "raw" / "ablation_replications.csv"
  if abl.exists():
    m7_rows = [
      float(r["residual_loss"])
      for r in csv.DictReader(abl.open(encoding="utf-8"))
      if r["configuration"] == "M7"
    ]
    if m7_rows:
      ref_m7 = statistics.mean(m7_rows)
  lines = [
    "% Table S5: completion-fatigue functional forms (M8 vs M7); 8 columns",
    r"\begin{tabular}{@{}lp{3.8cm}cccccl@{}}",
    r"\toprule",
    r"Form & Equation & $N$ & M7 & M8 & $\Delta$ & 95\% CI & Class \\",
    r"\midrule",
  ]
  with form_path.open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
      if r["contrast"] != "M8_vs_M7" or float(r["cross_member_relevance"]) != 0.7:
        continue
      m7 = float(r["mean_M7_comb"]) if r.get("mean_M7_comb") else (ref_m7 if ref_m7 is not None else float("nan"))
      m8 = float(r["mean_M8_comb"]) if r.get("mean_M8_comb") else (m7 - float(r["mean_comb_delta"]))
      lines.append(
        f"{r['form']} & {eq.get(r['form'], r['form'])} & {r['N']} & "
        f"{m7:.4f} & {m8:.4f} & {float(r['mean_comb_delta']):+.4f} & "
        f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & "
        f"{r['comb_class']} \\\\"
      )
  lines += [
    r"\bottomrule",
    r"\end{tabular}",
  ]
  write_tex("generated_supp_table_S5_model_forms.tex", lines)

  # --- S6: Workload x interval ---
  wl = ROOT / "results" / "workload_interval_factorial.csv"
  lines = [
    "% Table S6: workload x interval grid",
    r"\begin{tabular}{@{}rrrrrrrrl@{}}",
    r"\toprule",
    r"$n_e$ & $H$ & $n_e/H$ & Sec.\ $\Delta$ & Priv.\ $\Delta$ & Comb.\ $\Delta$ & 95\% CI & $+\%$/0\%/$-\%$ & Class \\",
    r"\midrule",
  ]
  with wl.open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
      pos = r.get("pos_pct", r.get("positive_pct"))
      null = r.get("null_pct")
      neg = r.get("neg_pct", r.get("negative_pct"))
      lines.append(
        f"{r['n_events']} & {int(float(r['H']))} & {float(r['event_density']):.3f} & "
        f"{float(r['mean_sec_delta']):+.4f} & {float(r['mean_priv_delta']):+.4f} & "
        f"{float(r['mean_comb_delta']):+.4f} & "
        f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & "
        f"{pos}/{null}/{neg} & {r['comb_class']} \\\\"
      )
  lines += [r"\bottomrule", r"\end{tabular}"]
  write_tex("generated_supp_table_S6_workload_interval.tex", lines)

  # --- S7: Aggregation audit (CORRECT rational NRL) ---
  raw = ROOT / "results" / "raw" / "ablation_replications.csv"
  weight_csv = ROOT / "results" / "weight_sweep.csv"
  by_rep: dict[int, dict[str, dict]] = {}
  for r in csv.DictReader(raw.open(encoding="utf-8")):
    if r["configuration"] in ("M7", "M8"):
      by_rep.setdefault(int(r["replication_id"]), {})[r["configuration"]] = r
  pairs = [(rid, d) for rid, d in sorted(by_rep.items()) if "M7" in d and "M8" in d]

  weight_by_ws = {
    float(r["w_s"]): r
    for r in csv.DictReader(weight_csv.open(encoding="utf-8"))
  }

  lines = [
    "% Table S7: NRL aggregation audit (exact Eq. (12) with derived B_sec/B_priv;",
    "% Alt. column = Phase-2 reconstructed potentials from rounded component NRLs)",
    r"\begin{tabular}{@{}rccccl@{}}",
    r"\toprule",
    r"$w_s$ & Exact $\Delta$ (Eq.~12) & Alt.\ $\Delta$ (reconstructed) & Linear $\Delta$ & Sign agree/disagree & 95\% CI (exact) \\",
    r"\midrule",
  ]
  agg_rows = []
  for i in range(11):
    ws = i / 10.0
    rat_deltas = []
    alt_deltas = []
    lin_deltas = []
    for _, d in pairs:
      m7, m8 = d["M7"], d["M8"]
      nrl7 = rational_nrl(m7, ws)
      nrl8 = rational_nrl(m8, ws)
      assert 0.0 - 1e-9 <= nrl7 <= 1.0 + 1e-9, f"NRL7 out of [0,1]: {nrl7}"
      assert 0.0 - 1e-9 <= nrl8 <= 1.0 + 1e-9, f"NRL8 out of [0,1]: {nrl8}"
      rd = nrl7 - nrl8
      assert abs(rd) <= 1.0 + 1e-9, f"rational delta out of [-1,1]: {rd}"
      rat_deltas.append(rd)
      alt_deltas.append(rational_nrl_reconstructed(m7, ws) - rational_nrl_reconstructed(m8, ws))
      lin_deltas.append(
        ws * (float(m7["security_nrl"]) - float(m8["security_nrl"]))
        + (1.0 - ws) * (float(m7["privacy_nrl"]) - float(m8["privacy_nrl"]))
      )
    rm, rlo, rhi = boot_ci(rat_deltas, seed=BOOT_SEED)
    am = statistics.mean(alt_deltas)
    lm = statistics.mean(lin_deltas)
    # Per-replication sign agreement (exact rational vs linear)
    agree = disagree = 0
    for a, b in zip(lin_deltas, rat_deltas):
      sa = 0 if abs(a) <= 1e-12 else (1 if a > 0 else -1)
      sb = 0 if abs(b) <= 1e-12 else (1 if b > 0 else -1)
      if sa == sb:
        agree += 1
      else:
        disagree += 1
    # Prefer authoritative weight-sweep means/CIs for displayed exact column
    wr = weight_by_ws[ws]
    display_rm = float(wr["mean_diff_M7_minus_M8"])
    display_lo = float(wr["diff_boot_ci95_lo"])
    display_hi = float(wr["diff_boot_ci95_hi"])
    # Consistency guard
    if abs(rm - display_rm) > 1e-5:
      raise SystemExit(
        f"S7 exact mean mismatch at ws={ws}: computed {rm} vs weight_sweep {display_rm}"
      )
    lines.append(
      f"{ws:.1f} & {display_rm:+.6f} & {am:+.6f} & {lm:+.6f} & {agree}/{disagree} & "
      f"$[{display_lo:+.6f},{display_hi:+.6f}]$ \\\\"
    )
    agg_rows.append({
      "ws": ws,
      "exact_delta": round(display_rm, 8),
      "exact_ci_lo": round(display_lo, 8),
      "exact_ci_hi": round(display_hi, 8),
      "alternative_reconstructed_delta": round(am, 8),
      "linear_delta": round(lm, 8),
      "sign_agree": agree,
      "sign_disagree": disagree,
      "N": len(pairs),
    })
  lines += [r"\bottomrule", r"\end{tabular}"]
  write_tex("generated_supp_table_S7_aggregation.tex", lines)

  audit_csv = ROOT / "results" / "nrl_aggregation_audit_ws.csv"
  with audit_csv.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(agg_rows[0].keys()))
    w.writeheader()
    w.writerows(agg_rows)
  # Mirror into local results/
  (OUT_DIR / "nrl_aggregation_audit_ws.csv").write_text(audit_csv.read_text(encoding="utf-8"), encoding="utf-8")

  # Update aggregation audit markdown
  priv_d = float(weight_by_ws[0.0]["mean_diff_M7_minus_M8"])
  sec_d = float(weight_by_ws[1.0]["mean_diff_M7_minus_M8"])
  mid = weight_by_ws[0.5]
  doc_lines = [
    "# NRL Aggregation Audit",
    "",
    "Source: `results/raw/ablation_replications.csv` (M7/M8 paired, P1).",
    f"N={len(pairs)} pairs. Bootstrap B={B}, seed={BOOT_SEED} (matches `weight_sweep.csv`).",
    "",
    "## Definitions",
    "",
    "**Exact rational combined NRL** (authoritative; matches manuscript Eq. (12), the engine, and the weight sweep):",
    "",
    r"$$\mathrm{NRL}_c(w_s)=\frac{w_s A^{\mathrm{sec}}_c+(1-w_s)A^{\mathrm{priv}}_c}"
    r"{w_s B^{\mathrm{sec}}+(1-w_s)B^{\mathrm{priv}}}$$",
    "",
    "with $B^{\\mathrm{sec}},B^{\\mathrm{priv}}$ identical across M7/M8 on a shared trace.",
    r"Paired $\Delta(w_s)=\mathrm{NRL}_{M7}(w_s)-\mathrm{NRL}_{M8}(w_s)$.",
    "At $w_s\\in\\{0,0.5,1\\}$ the exact stored engine values are used",
    "(`privacy_nrl`, `residual_loss`, `security_nrl`); at interior weights,",
    "exact per-trace $B^{\\mathrm{sec}}$ and $B^{\\mathrm{priv}}$ are taken from",
    "`results/derived/exact_potentials_from_traces.csv`, derived from the pinned",
    "trace generator and frozen seeds only (no M7/M8 behavioural transitions).",
    "These potentials satisfy $|0.5(B^{\\mathrm{sec}}+B^{\\mathrm{priv}})-"
    "\\texttt{total\\_potential\\_loss}|\\le 5\\times 10^{-7}$ (6-dp stored rounding).",
    "",
    "**Alternative reconstructed estimator** (Phase-2 path; audit only):",
    "recovers the potential *split* from rounded component NRLs and rescales to the",
    "stored total; retained for comparison only.",
    "",
    "**Linear weighted-component score** (alternative):",
    "",
    r"$$\Delta^{\mathrm{lin}}(w_s)=w_s\Delta_{\mathrm{sec}}+(1-w_s)\Delta_{\mathrm{priv}}$$",
    "",
    "## Endpoint invariants",
    "",
    f"- $\\Delta(w_s{{=}}0)$ = privacy NRL $\\Delta$ = {priv_d:+.6f}",
    f"- $\\Delta(w_s{{=}}1)$ = security NRL $\\Delta$ = {sec_d:+.6f}",
    f"- $\\Delta(w_s{{=}}0.5)$ = {float(mid['mean_diff_M7_minus_M8']):+.6f} "
    f"(CI $[{float(mid['diff_boot_ci95_lo']):+.6f},{float(mid['diff_boot_ci95_hi']):+.6f}]$)",
    "",
    "Sign agree/disagree counts paired replications where rational and linear per-replication signs agree or disagree.",
    "",
    f"Artifacts: `{audit_csv.relative_to(ROOT)}`, "
    "`results/generated_supp_table_S7_aggregation.tex`.",
    "",
  ]
  for dest in (ROOT / "docs" / "NRL_AGGREGATION_AUDIT.md", PAPER / "docs" / "NRL_AGGREGATION_AUDIT.md"):
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(doc_lines) + "\n", encoding="utf-8")

  # --- S8: Profile contrasts ---
  prof = ROOT / "results" / "profile_between_contrasts.csv"
  lines = [
    "% Table S8: between-profile exploratory contrasts",
    r"\begin{tabular}{@{}lrrl@{}}",
    r"\toprule",
    r"Contrast & Mean diff. & 95\% CI & Classification \\",
    r"\midrule",
  ]
  with prof.open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
      c = r["contrast"]
      if "P2" in c:
        label = r"$\bar\Delta_{P2}-\bar\Delta_{P1}$"
      elif "P3" in c:
        label = r"$\bar\Delta_{P3}-\bar\Delta_{P1}$"
      else:
        label = c.replace("_", r"\_")
      cls = "excludes 0 (exploratory)" if r["ci_excludes_zero"] == "yes" else "inconclusive (exploratory)"
      lines.append(
        f"{label} & {float(r['point']):+.6f} & "
        f"$[{float(r['boot_ci95_lo']):+.6f},{float(r['boot_ci95_hi']):+.6f}]$ & {cls} \\\\"
      )
  lines += [r"\bottomrule", r"\end{tabular}"]
  write_tex("generated_supp_table_S8_profile_contrasts.tex", lines)

  # --- S9: Denominator assertion (from stored audit if present, else recompute) ---
  denom_doc = ROOT / "docs" / "NRL_DENOMINATOR_AUDIT.md"
  N = 50
  sec_mis = priv_mis = 0
  max_dsec = max_dpriv = 0.0
  # Prefer not re-running 50 sims if audit says PASS
  if denom_doc.exists() and "PASS" in denom_doc.read_text(encoding="utf-8"):
    text = denom_doc.read_text(encoding="utf-8")
    import re
    m = re.search(r"Max \|sec_M7−sec_M8\|:\s*([0-9.e+-]+)", text)
    if m:
      max_dsec = float(m.group(1))
    m = re.search(r"Max \|priv_M7−priv_M8\|:\s*([0-9.e+-]+)", text)
    if m:
      max_dpriv = float(m.group(1))
  else:
    from src.engine.config import CONFIGURATIONS, SimulationParams
    from src.engine.household import load_household_profiles
    from src.engine.simulator import HouseholdSimulator
    from src.engine.trace import generate_trace

    profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
    sim = HouseholdSimulator(SimulationParams())
    for k in range(N):
      tr = generate_trace(42 + k, "P1", "combined", 30, 168.0, len(profile.members))
      r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, tr)
      r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, tr)
      dsec = abs(r7.security_potential_loss - r8.security_potential_loss)
      dpriv = abs(r7.privacy_potential_loss - r8.privacy_potential_loss)
      max_dsec = max(max_dsec, dsec)
      max_dpriv = max(max_dpriv, dpriv)
      if dsec >= 1e-9:
        sec_mis += 1
      if dpriv >= 1e-9:
        priv_mis += 1
  lines = [
    "% Table S9: denominator identity assertion",
    r"\begin{tabular}{@{}lr@{}}",
    r"\toprule",
    r"Check & Value \\",
    r"\midrule",
    f"Paired replications checked & {N} \\\\",
    f"Security denominator mismatches & {sec_mis} \\\\",
    f"Privacy denominator mismatches & {priv_mis} \\\\",
    f"Max $|\\Delta B^{{\\mathrm{{sec}}}}|$ & {max_dsec:.2e} \\\\",
    f"Max $|\\Delta B^{{\\mathrm{{priv}}}}|$ & {max_dpriv:.2e} \\\\",
    r"\bottomrule",
    r"\end{tabular}",
  ]
  write_tex("generated_supp_table_S9_denominator.tex", lines)

  # --- Morris accounting (auto from design JSON) ---
  design = json.loads((ROOT / "results" / "morris" / "morris_design.json").read_text(encoding="utf-8"))
  k = len(design["parameters"])
  r = int(design["r"])
  p = int(design["p"])
  n_panel = int(design["n_panel"])
  points_per_traj = k + 1
  total_points = r * points_per_traj
  sims_per_config = total_points * n_panel
  sims_total = sims_per_config * 2
  morris_tex = [
    "% Auto-generated Morris run accounting",
    rf"$r{{=}}{r}$ Morris trajectories; $k{{=}}{k}$ screened parameters; $p{{=}}{p}$ levels; "
    rf"panel $N{{=}}{n_panel}$ paired traces per parameter point.",
    rf"Points per trajectory: $k{{+}}1{{=}}{points_per_traj}$. "
    rf"Total parameter points: ${r}\times {points_per_traj}{{=}}{total_points}$.",
    rf"Simulator replications per configuration (M7 or M8): "
    rf"${total_points}\times {n_panel}{{=}}{sims_per_config}$.",
    rf"Total M7+M8 simulator replications: ${sims_total}$.",
  ]
  write_tex("generated_morris_accounting.tex", morris_tex)

  accounting_md = [
    "# Morris Run Accounting",
    "",
    "Generated from `results/morris/morris_design.json` (do not hand-edit counts).",
    "",
    "## Design",
    "",
    f"- Design seed: `{design['design_seed']}`",
    f"- Morris trajectories $r$: **{r}**",
    f"- Levels $p$: **{p}**",
    f"- Screened parameters $k$: **{k}**",
    f"- Parameter points per trajectory: $k+1$ = **{points_per_traj}**",
    f"- Elementary effects per trajectory: $k$ = **{k}**",
    f"- Paired traces per parameter point ($N_{{\mathrm{{panel}}}}$): **{n_panel}**",
    f"- Profile: **{design.get('profile', 'P1')}**",
    "",
    "## Derived counts",
    "",
    f"- Total parameter points: $r\\times(k+1)$ = **{total_points}**",
    f"- Simulator replications per configuration: "
    f"$r\\times(k+1)\\times N_{{\\mathrm{{panel}}}}$ = **{sims_per_config}**",
    f"- Total M7+M8 simulator replications: **{sims_total}**",
    "",
    "## Terminology",
    "",
    "- **Morris trajectory**: one elementary-effects path of length $k+1$.",
    "- **Parameter point**: one $(k)$-vector of parameter values on a trajectory.",
    "- **Paired trace**: one exogenous event stream replayed under M7 and M8.",
    "- **Simulator replication**: one configuration evaluated on one trace.",
    "- **Configuration evaluation**: one of {M7, M8} at one parameter point × one trace.",
    "",
    "Do not use “evaluation” ambiguously for any of the above.",
    "",
  ]
  for dest in (ROOT / "docs" / "MORRIS_RUN_ACCOUNTING.md", PAPER / "docs" / "MORRIS_RUN_ACCOUNTING.md"):
    dest.write_text("\n".join(accounting_md) + "\n", encoding="utf-8")

  print("Wrote S4-S9 tables and Morris accounting to", OUT_DIR)
  print(f"Morris: r={r} k={k} p={p} N={n_panel} points={total_points} sims/cfg={sims_per_config}")
  return 0


if __name__ == "__main__":
  sys.path.insert(0, str(ROOT / "src"))
  sys.path.insert(0, str(ROOT))
  raise SystemExit(main())
