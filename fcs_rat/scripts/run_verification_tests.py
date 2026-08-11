#!/usr/bin/env python3
"""Run verification tests without pytest; write results/test_report.txt."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

# Import test module and run functions manually
import tests.test_engine_verification as tv


def main() -> int:
  report_lines = []
  passed = failed = 0
  params = tv.SimulationParams()
  profile = tv.load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]

  tests = [
    ("weights_sum_to_one", lambda: tv.test_weights_sum_to_one(profile)),
    ("same_seed_same_log", lambda: tv.test_same_seed_same_log(params, profile)),
    ("m7_no_coordination", lambda: tv.test_m7_no_coordination_events(params, profile)),
    ("m7_local_education", lambda: tv.test_m7_has_local_education(params, profile)),
    ("edu_completion_gate", lambda: tv.test_education_learning_only_on_completion()),
    ("edu_efficacy_parity", lambda: tv.test_m8_no_education_efficacy_bonus(params)),
    ("m8_coordination_path", lambda: tv.test_m8_may_have_coordination(params, profile)),
    ("m8_education_clones", lambda: tv.test_m8_education_affects_clones(params, profile)),
    ("identical_trace", lambda: tv.test_identical_exogenous_trace_m7_m8(params, profile)),
    ("m7_m8_parity", lambda: tv.test_m7_m8_parameter_parity(params)),
    ("p_det_monotone", lambda: tv.test_higher_p_det_lowers_success()),
    ("compliance_monotone", lambda: tv.test_higher_compliance_lowers_success()),
    ("learning_reduces_q", lambda: tv.test_learning_reduces_susceptibility()),
    ("learning_decay", lambda: tv.test_learning_decay()),
    ("security_disabled", lambda: tv.test_security_disabled_no_detection(params, profile)),
    ("golden_traces", lambda: tv.test_golden_trace_determinism(params, profile)),
    ("susceptibility_scale", lambda: tv.test_susceptibility_scale_affects_compromise(params, profile)),
    ("weight_sweep_math", lambda: __import__("tests.test_weight_sweep_consistency", fromlist=["x"]).test_weight_sweep_rational_matches_csv_and_latex()),
  ]

  for name, fn in tests:
    try:
      fn()
      report_lines.append(f"PASS  {name}")
      passed += 1
    except Exception as e:
      report_lines.append(f"FAIL  {name}: {e}")
      report_lines.append(traceback.format_exc())
      failed += 1

  summary = f"\nTotal: {passed} passed, {failed} failed"
  report_lines.append(summary)
  text = "\n".join(report_lines)
  out = ROOT / "results" / "test_report.txt"
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(text, encoding="utf-8")
  print(text)
  return 0 if failed == 0 else 1


if __name__ == "__main__":
  raise SystemExit(main())
