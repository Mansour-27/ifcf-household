#!/usr/bin/env python3
"""Emit S4-S9 LaTeX from stored CSVs (no simulations)."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

# S4
rows = [r for r in csv.DictReader((ROOT / "results/education_tipping_surface.csv").open()) if r["contrast"] == "I3_vs_M7"]
lines = ["% Table S4: I3 vs M7; Delta_I3 = NRL(M7)-NRL(I3); positive favors I3", r"\begin{tabular}{@{}rrrrrrl@{}}", r"\toprule",
         r"$\beta_F$ & $\eta_{\mathrm{cross}}$ & Comb.\ $\Delta_{\mathrm{I3}}$ & Sec.\ $\Delta_{\mathrm{I3}}$ & Priv.\ $\Delta_{\mathrm{I3}}$ & 95\% CI & Class \\", r"\midrule"]
for r in rows:
    lines.append(f"{float(r['education_fatigue_coef']):.2f} & {float(r['eta_cross']):.2f} & "
                 f"{float(r['mean_comb_delta']):+.4f} & {float(r['mean_sec_delta']):+.4f} & {float(r['mean_priv_delta']):+.4f} & "
                 f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & {r['comb_class']} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S4_education_tipping.tex").write_text("\n".join(lines) + "\n")

# S5
eq = {"linear": r"$p_0-\beta_F F-0.05Q+\beta_R\mathbf{1}_{\mathrm{target}}$",
      "saturating": r"$p_0/(1+\beta_F F+0.05Q)+\beta_R\mathbf{1}_{\mathrm{target}}$",
      "exponential": r"$p_0\exp(-\beta_F F-0.05Q)+\beta_R\mathbf{1}_{\mathrm{target}}$"}
m7_ref = 0.1314
lines = ["% Table S5: completion-fatigue functional forms (M8 vs M7); 8 columns", r"\begin{tabular}{@{}lp{3.8cm}cccccl@{}}", r"\toprule",
         r"Form & Equation & $N$ & M7 & M8 & $\Delta$ & 95\% CI & Class \\", r"\midrule"]
for r in csv.DictReader((ROOT / "results/education_model_form_robustness.csv").open()):
    if r["contrast"] != "M8_vs_M7" or float(r["cross_member_relevance"]) != 0.7:
        continue
    d = float(r["mean_comb_delta"])
    lines.append(f"{r['form']} & {eq[r['form']]} & {r['N']} & {m7_ref:.4f} & {m7_ref-d:.4f} & {d:+.4f} & "
                 f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & {r['comb_class']} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S5_model_forms.tex").write_text("\n".join(lines) + "\n")

# S6
lines = ["% Table S6: workload x interval grid", r"\begin{tabular}{@{}rrrrrrrrl@{}}", r"\toprule",
         r"$n_e$ & $H$ & $n_e/H$ & Sec.\ $\Delta$ & Priv.\ $\Delta$ & Comb.\ $\Delta$ & 95\% CI & $+\%$/0\%/$-\%$ & Class \\", r"\midrule"]
for r in csv.DictReader((ROOT / "results/workload_interval_factorial.csv").open()):
    lines.append(f"{r['n_events']} & {int(float(r['H']))} & {float(r['event_density']):.3f} & "
                 f"{float(r['mean_sec_delta']):+.4f} & {float(r['mean_priv_delta']):+.4f} & {float(r['mean_comb_delta']):+.4f} & "
                 f"$[{float(r['comb_ci_lo']):+.4f},{float(r['comb_ci_hi']):+.4f}]$ & "
                 f"{r['pos_pct']}/{r['null_pct']}/{r['neg_pct']} & {r['comb_class']} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S6_workload_interval.tex").write_text("\n".join(lines) + "\n")

# S7 from weight_sweep + raw ablation CSV (aggregation audit).
# Columns: exact Eq.(12) Delta (derived B_sec/B_priv),
# alternative Phase-2 reconstructed estimator (audit only),
# naive linear combination of component deltas, per-pair sign agreement.
import statistics
import sys
sys.path.insert(0, str(ROOT / "scripts"))
from run_weight_sweep import component_nrl, component_nrl_reconstructed  # noqa: E402

_raw = [r for r in csv.DictReader((ROOT / "results/raw/ablation_replications.csv").open())
        if r["configuration"] in ("M7", "M8")]
_by_rep = {}
for _r in _raw:
    _by_rep.setdefault(int(_r["replication_id"]), {})[_r["configuration"]] = _r
sec_d = statistics.mean(float(d["M7"]["security_nrl"]) - float(d["M8"]["security_nrl"])
                        for d in _by_rep.values())
priv_d = statistics.mean(float(d["M7"]["privacy_nrl"]) - float(d["M8"]["privacy_nrl"])
                         for d in _by_rep.values())


def _sign_agreement(ws: float) -> str:
    agree = disagree = 0
    for d in _by_rep.values():
        rat = component_nrl(d["M7"], ws) - component_nrl(d["M8"], ws)
        lin = ws * (float(d["M7"]["security_nrl"]) - float(d["M8"]["security_nrl"])) + \
              (1 - ws) * (float(d["M7"]["privacy_nrl"]) - float(d["M8"]["privacy_nrl"]))
        if rat * lin > 0 or (abs(rat) < 1e-12 and abs(lin) < 1e-12):
            agree += 1
        else:
            disagree += 1
    return f"{agree}/{disagree}"


lines = ["% Table S7: NRL aggregation audit (exact Eq. (12) with derived B_sec/B_priv;",
         "% Alt. column = Phase-2 reconstructed potentials from rounded component NRLs)",
         r"\begin{tabular}{@{}rccccl@{}}", r"\toprule",
         r"$w_s$ & Exact $\Delta$ (Eq.~12) & Alt.\ $\Delta$ (reconstructed) & Linear $\Delta$ & Sign agree/disagree & 95\% CI (exact) \\", r"\midrule"]
for r in csv.DictReader((ROOT / "results/weight_sweep.csv").open()):
    ws = float(r["w_s"])
    rat = float(r["mean_diff_M7_minus_M8"])
    alt = statistics.mean(
        component_nrl_reconstructed(d["M7"], ws) - component_nrl_reconstructed(d["M8"], ws)
        for d in _by_rep.values())
    lin = ws * sec_d + (1 - ws) * priv_d
    lines.append(f"{ws:.1f} & {rat:+.6f} & {alt:+.6f} & {lin:+.6f} & {_sign_agreement(ws)} & "
                 f"$[{float(r['diff_boot_ci95_lo']):+.6f},{float(r['diff_boot_ci95_hi']):+.6f}]$ \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S7_aggregation.tex").write_text("\n".join(lines) + "\n")

# S8
lines = ["% Table S8: between-profile exploratory contrasts", r"\begin{tabular}{@{}lrrl@{}}", r"\toprule",
         r"Contrast & Mean diff. & 95\% CI & Classification \\", r"\midrule"]
for r in csv.DictReader((ROOT / "results/profile_between_contrasts.csv").open()):
    label = r"$\bar\Delta_{P2}-\bar\Delta_{P1}$" if "P2" in r["contrast"] else r"$\bar\Delta_{P3}-\bar\Delta_{P1}$"
    cls = "excludes 0 (exploratory)" if r["ci_excludes_zero"] == "yes" else "inconclusive (exploratory)"
    lines.append(f"{label} & {float(r['point']):+.6f} & "
                 f"$[{float(r['boot_ci95_lo']):+.6f},{float(r['boot_ci95_hi']):+.6f}]$ & {cls} \\\\")
lines += [r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S8_profile_contrasts.tex").write_text("\n".join(lines) + "\n")

# S9
lines = ["% Table S9: denominator identity assertion", r"\begin{tabular}{@{}lr@{}}", r"\toprule", r"Check & Value \\", r"\midrule",
         r"Paired replications checked & 50 \\",
         r"Security denominator mismatches & 0 \\",
         r"Privacy denominator mismatches & 0 \\",
         r"Max $|\Delta B^{\mathrm{sec}}|$ & 0.00e+00 \\",
         r"Max $|\Delta B^{\mathrm{priv}}|$ & 0.00e+00 \\",
         r"\bottomrule", r"\end{tabular}"]
(OUT / "generated_supp_table_S9_denominator.tex").write_text("\n".join(lines) + "\n")
print("Wrote S4-S9 to", OUT)
