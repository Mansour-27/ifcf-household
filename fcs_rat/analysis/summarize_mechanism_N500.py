#!/usr/bin/env python3
"""Summarize mechanism ablation I0–I7 with paired bootstrap vs I0."""

from __future__ import annotations

import csv
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "mechanism_ablation_N500.csv"
OUT_SUM = ROOT / "results" / "mechanism_ablation_N500_summary.csv"
OUT_TEX = ROOT / "results" / "generated_mechanism_table.tex"
OUT_BURDEN = ROOT / "results" / "generated_mechanism_burden_table.tex"
OUT_FIG = ROOT / "figures" / "mechanism_ablation_N500.pdf"

BOOT_SEED = 20260717
B = 5000


def bootstrap_ci(diffs: list[float], seed: int = BOOT_SEED, n_boot: int = B):
  rng = random.Random(seed)
  n = len(diffs)
  means = [statistics.mean(diffs[rng.randrange(n)] for _ in range(n)) for _ in range(n_boot)]
  means.sort()
  return statistics.mean(diffs), means[int(0.025 * n_boot)], means[int(0.975 * n_boot)]


def main() -> None:
  if not RAW.exists():
    print(f"Missing {RAW}", file=sys.stderr)
    sys.exit(1)
  rows = list(csv.DictReader(RAW.open(encoding="utf-8")))
  by_cfg: dict[str, list[dict]] = defaultdict(list)
  by_rep: dict[int, dict[str, dict]] = defaultdict(dict)
  for r in rows:
    by_cfg[r["configuration"]].append(r)
    by_rep[int(r["replication_id"])][r["configuration"]] = r

  order = [f"I{i}" for i in range(8)]
  summary = []
  for cfg in order:
    xs = by_cfg[cfg]
    diffs = []
    pos = null = neg = 0
    for rid, d in by_rep.items():
      if "I0" not in d or cfg not in d:
        continue
      diff = float(d["I0"]["residual_loss"]) - float(d[cfg]["residual_loss"])
      diffs.append(diff)
      if abs(diff) < 1e-12:
        null += 1
      elif diff > 0:
        pos += 1
      else:
        neg += 1
    dm, dlo, dhi = bootstrap_ci(diffs) if cfg != "I0" else (0.0, 0.0, 0.0)
    if cfg == "I0":
      pos = null = neg = 0
      dm = dlo = dhi = 0.0
    def m(key):
      return statistics.mean(float(x[key]) for x in xs)

    summary.append({
      "configuration": cfg,
      "N": len(xs),
      "mean_combined_nrl": round(m("residual_loss"), 6),
      "mean_security_nrl": round(m("security_nrl"), 6),
      "mean_privacy_nrl": round(m("privacy_nrl"), 6),
      "paired_diff_vs_I0": round(dm, 6),
      "diff_boot_ci95_lo": round(dlo, 6),
      "diff_boot_ci95_hi": round(dhi, 6),
      "positive_count": pos,
      "null_count": null,
      "negative_count": neg,
      "mean_offered": round(m("education_offered_count"), 3),
      "mean_completed": round(m("education_completed_count"), 3),
      "mean_unnecessary_policy": round(m("unnecessary_policy_change_count"), 3),
      "mean_benign_blocks": round(m("benign_action_block_count"), 3),
      "mean_alert_fatigue": round(m("mean_alert_fatigue"), 6),
      "mean_alerts": round(m("alert_count"), 3),
      "ci_excludes_zero": (
        "yes" if cfg != "I0" and (dhi < -1e-12 or dlo > 1e-12) else ("n/a" if cfg == "I0" else "no")
      ),
    })

  with OUT_SUM.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=summary[0].keys())
    w.writeheader()
    w.writerows(summary)

  lines = [
    r"% Auto-generated mechanism table — do not edit",
    r"\begin{tabular}{lcccccc}",
    r"\toprule",
    r"ID & Comb.\ NRL & Sec.\ NRL & Priv.\ NRL & $\Delta$ vs I0 & 95\% boot CI & $+$/0/$-$ \\",
    r"\midrule",
  ]
  for s in summary:
    if s["configuration"] == "I0":
      lines.append(
        f"{s['configuration']} & {s['mean_combined_nrl']:.4f} & {s['mean_security_nrl']:.4f} & "
        f"{s['mean_privacy_nrl']:.4f} & --- & --- & --- \\\\"
      )
    else:
      lines.append(
        f"{s['configuration']} & {s['mean_combined_nrl']:.4f} & {s['mean_security_nrl']:.4f} & "
        f"{s['mean_privacy_nrl']:.4f} & {s['paired_diff_vs_I0']:+.4f} & "
        f"$[{s['diff_boot_ci95_lo']:+.4f},{s['diff_boot_ci95_hi']:+.4f}]$ & "
        f"{s['positive_count']}/{s['null_count']}/{s['negative_count']} \\\\"
      )
  lines += [r"\bottomrule", r"\end{tabular}"]
  OUT_TEX.write_text("\n".join(lines) + "\n", encoding="utf-8")

  burden = [
    r"% Mechanism ablation burden metrics (Supplementary Material S1)",
    r"\begin{tabular}{@{}lcccccc@{}}",
    r"\toprule",
    r"ID & Offered & Completed & FP pol.\ esc. & Benign blocks & Alert fatigue & Alerts \\",
    r"\midrule",
  ]
  for s in summary:
    burden.append(
      f"{s['configuration']} & {s['mean_offered']:.2f} & {s['mean_completed']:.2f} & "
      f"{s['mean_unnecessary_policy']:.2f} & {s['mean_benign_blocks']:.2f} & "
      f"{s['mean_alert_fatigue']:.2f} & {s['mean_alerts']:.2f} \\\\"
    )
  burden += [r"\bottomrule", r"\end{tabular}"]
  OUT_BURDEN.parent.mkdir(parents=True, exist_ok=True)
  OUT_BURDEN.write_text("\n".join(burden) + "\n", encoding="utf-8")

  try:
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    mpl.rcParams["pdf.fonttype"] = 42
    mpl.rcParams["ps.fonttype"] = 42
    mpl.rcParams["font.family"] = "DejaVu Sans"
  except ImportError:
    print("matplotlib missing; skipped figure")
  else:
    # Paired Δ vs I0 with bootstrap CIs (I1–I7); also sec/priv markers
    mechs = [s for s in summary if s["configuration"] != "I0"]
    labels = [s["configuration"] for s in mechs]
    xs = list(range(len(mechs)))
    comb = [s["paired_diff_vs_I0"] for s in mechs]
    lo = [s["diff_boot_ci95_lo"] for s in mechs]
    hi = [s["diff_boot_ci95_hi"] for s in mechs]
    yerr = [[c - a for c, a in zip(comb, lo)], [b - c for b, c in zip(hi, comb)]]

    # Security / privacy paired means vs I0
    sec_d, priv_d = [], []
    for s in mechs:
      cfg = s["configuration"]
      sd, pd_ = [], []
      for rid, d in by_rep.items():
        if "I0" not in d or cfg not in d:
          continue
        sd.append(float(d["I0"]["security_nrl"]) - float(d[cfg]["security_nrl"]))
        pd_.append(float(d["I0"]["privacy_nrl"]) - float(d[cfg]["privacy_nrl"]))
      sec_d.append(statistics.mean(sd) if sd else 0.0)
      priv_d.append(statistics.mean(pd_) if pd_ else 0.0)

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.errorbar(xs, comb, yerr=yerr, fmt="o", color="#4C78A8", capsize=3,
                label=r"Combined $\Delta$ (95% boot CI)")
    ax.scatter([x - 0.12 for x in xs], sec_d, marker="s", s=28, color="#E45756",
               label=r"Security $\Delta$")
    ax.scatter([x + 0.12 for x in xs], priv_d, marker="D", s=28, color="#54A24B",
               label=r"Privacy $\Delta$")
    ax.axhline(0.0, color="gray", linestyle="--", linewidth=1)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel(r"Paired $\Delta$ = NRL(I0)$-$NRL($I_k$)")
    ax.set_xlabel("Mechanism")
    # Title omitted: Elsevier prefers captions outside the image area.
    ax.legend(loc="best", fontsize=8)
    fig.tight_layout()
    OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG)
    plt.close(fig)

  print(f"Wrote {OUT_SUM}, {OUT_TEX}, {OUT_FIG}")
  for s in summary:
    print(
      f"{s['configuration']}: NRL={s['mean_combined_nrl']:.4f} "
      f"Δ={s['paired_diff_vs_I0']:+.4f} CI=[{s['diff_boot_ci95_lo']:+.4f},{s['diff_boot_ci95_hi']:+.4f}] "
      f"excl0={s['ci_excludes_zero']}"
    )


if __name__ == "__main__":
  main()
