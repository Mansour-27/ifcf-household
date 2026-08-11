#!/usr/bin/env python3
"""Generate Morris LaTeX tables and figures from morris_effects.csv."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EFFECTS = ROOT / "results" / "morris" / "morris_effects.csv"
DESIGN = ROOT / "results" / "morris" / "morris_design.json"
OUT_TEX = ROOT / "results" / "generated_morris_table.tex"
OUT_SUPP = ROOT / "results" / "generated_morris_notes.tex"
OUT_FIG1 = ROOT / "figures" / "morris_delta_mu_star.pdf"
OUT_FIG2 = ROOT / "figures" / "morris_security_privacy.pdf"

PRIMARY = "paired_diff_M7_minus_M8"


def _setup_mpl():
  import matplotlib as mpl
  mpl.rcParams["pdf.fonttype"] = 42
  mpl.rcParams["ps.fonttype"] = 42
  mpl.rcParams["font.family"] = "DejaVu Sans"


def main() -> None:
  design = json.loads(DESIGN.read_text(encoding="utf-8"))
  r = int(design["r"])
  bounds = {p["name"]: (p["low"], p["high"]) for p in design["parameters"]}
  rows = list(csv.DictReader(EFFECTS.open(encoding="utf-8")))
  primary = [r0 for r0 in rows if r0["outcome"] == PRIMARY]
  primary.sort(key=lambda x: -float(x["mu_star"]))
  rank = {x["parameter"]: i + 1 for i, x in enumerate(primary)}

  lines = [
    r"% Auto-generated Morris table (compact; notes in prose / supplement)",
    r"\begin{tabular}{@{}lccccc@{}}",
    r"\toprule",
    r"Parameter & Range & $\mu^\star$ & $\sigma$ & 95\% CI & Rank \\",
    r"\midrule",
  ]
  note_lines = [
    r"% Morris parameter notes (supplement)",
    r"\begin{itemize}\setlength{\itemsep}{0.15em}",
  ]
  interp = {
    "p_enforce": "privacy enforcement shifts the privacy NRL component",
    "integration_policy_boost": "temporary policy-boost magnitude",
    "boost_duration_events": "duration of integration policy boost",
    "p_fp": "false-positive rate / alert burden",
    "attack_intensity": "threat-potency scale (severity/$q$; not arrival rate; implementation field)",
    "p_det": "detector sensitivity (mixed-sign $\\mu$)",
    "p_auto_block": "automatic blocking probability",
    "cross_member_relevance": "cross-member education targeting",
    "p_complete_base": "education completion probability",
    "eta_edu": "per-completion learning efficacy",
    "baseline_susceptibility_scale": "scales absolute susceptibility via $q_0/q_{0,\\mathrm{ref}}$",
  }
  for x in primary:
    p = x["parameter"]
    lo, hi = bounds.get(p, ("?", "?"))
    boot = ""
    if x.get("mu_star_boot_lo"):
      boot = f"[{float(x['mu_star_boot_lo']):.4f},{float(x['mu_star_boot_hi']):.4f}]"
    p_tex = p.replace('_', r'\_')
    lines.append(
      f"{p_tex} & [{lo},{hi}] & {float(x['mu_star']):.4f} & "
      f"{float(x['sigma']):.4f} & {boot} & {rank[p]} \\\\"
    )
    if p in interp:
      note_lines.append(rf"\item \texttt{{{p_tex}}}: {interp[p]}.")
  lines += [r"\bottomrule", r"\end{tabular}"]
  note_lines.append(r"\end{itemize}")
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
  OUT_SUPP.write_text("\n".join(note_lines) + "\n", encoding="utf-8")

  try:
    _setup_mpl()
    import matplotlib.pyplot as plt
  except ImportError:
    print("no matplotlib")
    return

  fig, ax = plt.subplots(figsize=(7, 4.5))
  params = [x["parameter"] for x in primary]
  mus = [float(x["mu_star"]) for x in primary]
  ax.barh(params[::-1], mus[::-1], color="#4C78A8")
  ax.set_xlabel(r"Morris $\mu^\star$ on paired M7$-$M8 combined NRL")
  # Title omitted: Elsevier prefers captions outside the image area.
  fig.tight_layout()
  OUT_FIG1.parent.mkdir(parents=True, exist_ok=True)
  fig.savefig(OUT_FIG1)
  plt.close(fig)

  # Figure 2: distinct markers + legend only (no on-plot text; avoids origin overlap)
  sec = {x["parameter"]: float(x["mu_star"]) for x in rows if x["outcome"] == "M8_security_nrl"}
  priv = {x["parameter"]: float(x["mu_star"]) for x in rows if x["outcome"] == "M8_privacy_nrl"}
  top_params = [x["parameter"] for x in primary[:10]]
  xs = [sec.get(p, 0) for p in top_params]
  ys = [priv.get(p, 0) for p in top_params]
  markers = ["o", "s", "D", "^", "v", "P", "X", "*", "h", "p"]
  colors = [
    "#4C78A8", "#F58518", "#E45756", "#72B7B2", "#54A24B",
    "#EECA3B", "#B279A2", "#FF9DA6", "#9D755D", "#BAB0AC",
  ]
  fig, ax = plt.subplots(figsize=(7.4, 5.4))
  handles = []
  for i, (p, xv, yv) in enumerate(zip(top_params, xs, ys)):
    h = ax.scatter(
      [xv], [yv], s=70, marker=markers[i], color=colors[i],
      edgecolors="black", linewidths=0.4, zorder=3, label=f"{i + 1}. {p}",
    )
    handles.append(h)
  ax.legend(
    handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.5),
    fontsize=7, frameon=True, title="Parameters", borderaxespad=0.0,
  )
  ax.set_xlabel(r"$\mu^\star$ on M8 security NRL")
  ax.set_ylabel(r"$\mu^\star$ on M8 privacy NRL")
  ax.set_title("Morris: security vs privacy sensitivity (top 10)")
  fig.tight_layout()
  fig.savefig(OUT_FIG2, bbox_inches="tight")
  plt.close(fig)
  # Also write a compact coordinate table for the supplement (readable when markers coincide)
  coord_tex = ROOT / "results" / "generated_morris_sec_priv_coords.tex"
  clines = [
    r"% Auto-generated Morris sec/priv coordinates (top 10 by combined $\mu^\star$)",
    r"\begin{tabular}{@{}rlcc@{}}",
    r"\toprule",
    r"\# & Parameter & Sec.\ $\mu^\star$ & Priv.\ $\mu^\star$ \\",
    r"\midrule",
  ]
  for i, p in enumerate(top_params, start=1):
    pname = p.replace("_", r"\_")
    clines.append(
      f"{i} & \\texttt{{{pname}}} & "
      f"{sec.get(p, 0):.4f} & {priv.get(p, 0):.4f} \\\\"
    )
  clines += [r"\bottomrule", r"\end{tabular}"]
  coord_tex.write_text("\n".join(clines) + "\n", encoding="utf-8")

  print(f"Wrote {OUT_TEX}, {OUT_FIG1}, {OUT_FIG2}, {coord_tex}")


if __name__ == "__main__":
  main()
