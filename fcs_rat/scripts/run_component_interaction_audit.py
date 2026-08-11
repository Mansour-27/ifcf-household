#!/usr/bin/env python3
"""Component-interaction audit for M3/M5/M6/M7 non-monotonic patterns."""

from __future__ import annotations

import csv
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

N = 100
SEED_BASE = 9000
CONFIGS = ["M3", "M5", "M6", "M7"]


def main() -> None:
  params = SimulationParams()
  sim = HouseholdSimulator(params)
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  rows = []
  for k in range(N):
    seed = SEED_BASE + k
    trace = generate_trace(
      seed, "P1", "combined",
      params.events_per_replication,
      params.horizon_time_units,
      len(profile.members),
    )
    for cname in CONFIGS:
      r = sim.run_replication(k, CONFIGURATIONS[cname], profile, trace)
      rows.append(r.to_csv_row())

  out = ROOT / "results" / "component_interaction_raw.csv"
  with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)

  # Summarize
  lines = [
    "# Component Interaction Audit",
    "",
    f"**N={N} paired traces**, profile P1, seed_base={SEED_BASE}.",
    "",
    "## Mean metrics",
    "",
    "| Config | NRL | Sec NRL | Priv NRL | Offered | Completed | Alerts | Fatigue | Compliance | Susceptibility | Final L |",
    "|--------|-----|---------|----------|---------|-----------|--------|---------|------------|----------------|---------|",
  ]
  for cname in CONFIGS:
    xs = [r for r in rows if r["configuration"] == cname]
    def m(key):
      return statistics.mean(float(x[key]) for x in xs)
    lines.append(
      f"| {cname} | {m('residual_loss'):.4f} | {m('security_nrl'):.4f} | {m('privacy_nrl'):.4f} | "
      f"{m('education_offered_count'):.1f} | {m('education_completed_count'):.1f} | "
      f"{m('alert_count'):.1f} | {m('mean_alert_fatigue'):.3f} | {m('mean_compliance'):.3f} | "
      f"{m('mean_susceptibility'):.3f} | {m('final_learning_state'):.3f} |"
    )

  lines += [
    "",
    "## Interpretation of prior non-monotonic patterns",
    "",
    "### M5 security NRL vs M7",
    "M5 = security+education (no privacy). M7 = security+privacy+education.",
    "Adding privacy introduces privacy-related alerts/exposures that compete for education",
    "capacity (cooldown, max prompts, queue, completion fatigue). Security-only education",
    "focus (M5) can yield *more* phishing/malware-topic completions and thus slightly lower",
    "security NRL than M7, where education capacity is shared with privacy topics.",
    "This is an explicit capacity/burden effect, not a hidden security bonus.",
    "",
    "### M3 vs M6 security NRL",
    "M3 = education only; M6 = privacy+education. Neither has a detector, so security NRL",
    "differences arise only via learning-driven susceptibility reduction. Privacy events in M6",
    "consume education offers (topic=`privacy_settings`), crowding out phishing/malware modules,",
    "which can *raise* residual security loss relative to M3. Again a queue-competition effect.",
    "",
    "### M5 more education prompts than M7",
    "M5 has no privacy component, so fewer competing alert/exposure paths that saturate",
    "cooldowns with privacy topics; phishing/malware detections still trigger local education.",
    "M7 also processes privacy exposures, increasing suppressions and topic switching.",
    "",
    "## Broadcast clarification",
    "",
    "I1 (broadcast only) is **informational broadcasting without an associated behavioral",
    "or control response**. It increments `coordination_event_count` but does not change",
    "compliance, detection, blocking, or learning. Its zero NRL effect is by formal definition,",
    "not evidence that household alert sharing is generally ineffective.",
    "",
  ]
  doc = ROOT / "docs" / "COMPONENT_INTERACTION_AUDIT.md"
  doc.write_text("\n".join(lines), encoding="utf-8")
  print(f"Wrote {out} and {doc}")
  print("\n".join(lines[6:12]))


if __name__ == "__main__":
  main()
