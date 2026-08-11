#!/usr/bin/env python3
"""Deterministic low/high audit of baseline_susceptibility_scale."""

from __future__ import annotations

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

DOC = ROOT / "docs" / "SUSCEPTIBILITY_PARAMETER_AUDIT.md"


def run(qs: float, seed: int = 42):
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  params = replace(SimulationParams(), baseline_susceptibility_scale=qs)
  sim = HouseholdSimulator(params)
  trace = generate_trace(seed, "P1", "combined", params.events_per_replication,
                         params.horizon_time_units, len(profile.members))
  r = sim.run_replication(0, CONFIGURATIONS["M7"], profile, trace)
  return {
    "qs": qs,
    "compromise_count": r.compromise_count,
    "compromise_probability": r.compromise_probability,
    "security_realized_loss": r.security_realized_loss,
    "security_nrl": r.security_nrl,
    "combined_nrl": r.residual_loss,
    "mean_susceptibility": r.mean_susceptibility,
  }


def main() -> None:
  # Pre-fix residual evidence (documented): relative to member.q0 cancelled qs.
  # Post-fix: q0_ref is unscaled profile baseline.
  low = run(0.7)
  mid = run(1.0)
  high = run(1.3)

  changed = any(
    abs(low[k] - high[k]) > 1e-12
    for k in (
      "compromise_count", "compromise_probability", "security_realized_loss",
      "security_nrl", "combined_nrl", "mean_susceptibility",
    )
  )

  lines = [
    "# Susceptibility Parameter Audit",
    "",
    "## Pre-fix defect",
    "",
    "Attack success used",
    "",
    "```",
    "q_ij = q_event * (q_i / member.q0)",
    "q_i  = member.q0 * (1 - kappa_q * L)",
    "```",
    "",
    "so $q_{ij}=q_{\\mathrm{event}}(1-\\kappa_q L)$. Scaling `member.q0` by "
    "`baseline_susceptibility_scale` cancelled in the ratio. Morris therefore reported "
    "exact zero elementary effects for this parameter.",
    "",
    "## Fix (baseline-preserving)",
    "",
    "Store unscaled profile susceptibility as `q0_ref` and scale only `q0`:",
    "",
    "```",
    "q_ij = q_event * (q_i / q0_ref)",
    "q_i  = q0_ref * scale * (1 - kappa_q * L)",
    "```",
    "",
    "When `scale=1` and $L=0$, $q_{ij}=q_{\\mathrm{event}}$ (primary ablation unchanged). "
    "When `scale` varies, absolute attack success changes.",
    "",
    "## Deterministic low/high probe (M7, seed=42, P1)",
    "",
    "| scale | compromises | p(compromise) | sec realized | sec NRL | combined NRL | mean q |",
    "|------:|------------:|--------------:|-------------:|--------:|-------------:|-------:|",
  ]
  for row in (low, mid, high):
    lines.append(
      f"| {row['qs']:.1f} | {row['compromise_count']} | {row['compromise_probability']:.4f} | "
      f"{row['security_realized_loss']:.4f} | {row['security_nrl']:.4f} | "
      f"{row['combined_nrl']:.4f} | {row['mean_susceptibility']:.4f} |"
    )
  lines += [
    "",
    f"**Low vs high outcomes differ:** {'yes' if changed else 'no'}",
    "",
    "## Interpretation",
    "",
  ]
  if changed:
    # Check whether NRL moves with absolute loss
    abs_moves = abs(low["security_realized_loss"] - high["security_realized_loss"]) > 1e-9
    nrl_moves = abs(low["security_nrl"] - high["security_nrl"]) > 1e-9
    if abs_moves and not nrl_moves:
      lines.append(
        "Absolute security loss changes while security NRL does not: potential denominators "
        "scale proportionally with realized loss under this threat model, so relative NRL "
        "can mask susceptibility. Report compromise probability / absolute loss alongside NRL."
      )
    else:
      lines.append(
        "Compromise counts, absolute security loss, and/or security NRL respond to the scale "
        "after the `q0_ref` fix. The parameter is connected; Morris must be re-run."
      )
  else:
    lines.append(
      "ERROR: outcomes still invariant — parameter remains disconnected."
    )
  lines.append("")
  DOC.write_text("\n".join(lines), encoding="utf-8")
  print(f"Wrote {DOC}")
  for row in (low, mid, high):
    print(row)


if __name__ == "__main__":
  main()
