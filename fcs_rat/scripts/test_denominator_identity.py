#!/usr/bin/env python3
"""Assert M7/M8 share identical potential-loss denominators on shared traces (N=50)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from src.engine.config import CONFIGURATIONS, SimulationParams
from src.engine.household import load_household_profiles
from src.engine.simulator import HouseholdSimulator
from src.engine.trace import generate_trace

DOC = ROOT / "docs" / "NRL_DENOMINATOR_AUDIT.md"
N = 50
SEED_BASE = 42
TOL = 1e-9


def main() -> int:
  profile = load_household_profiles(ROOT / "config" / "household_profiles.json")["P1"]
  sim = HouseholdSimulator(SimulationParams())
  failures = []
  rows = []
  for k in range(N):
    seed = SEED_BASE + k
    tr = generate_trace(seed, "P1", "combined", 30, 168.0, len(profile.members))
    r7 = sim.run_replication(k, CONFIGURATIONS["M7"], profile, tr)
    r8 = sim.run_replication(k, CONFIGURATIONS["M8"], profile, tr)
    dsec = abs(r7.security_potential_loss - r8.security_potential_loss)
    dpriv = abs(r7.privacy_potential_loss - r8.privacy_potential_loss)
    ok = dsec < TOL and dpriv < TOL
    rows.append((k, seed, r7.security_potential_loss, r8.security_potential_loss,
                 r7.privacy_potential_loss, r8.privacy_potential_loss, dsec, dpriv, ok))
    if not ok:
      failures.append(rows[-1])

  status = "PASS" if not failures else "FAIL"
  lines = [
    "# NRL Denominator Identity Audit",
    "",
    "Hypothesis: on a fixed event trace, configuration (M7 vs M8) must not change "
    "security or privacy **potential-loss denominators**. Only realized losses / NRL "
    "numerators may differ.",
    "",
    f"- N pairs: {N}",
    f"- Seed base: {SEED_BASE} (seed = base + k)",
    f"- Trace: P1 combined, 30 events, H=168",
    f"- Tolerance: {TOL}",
    f"- Result: **{status}**",
    f"- Failures: {len(failures)}/{N}",
    "",
  ]
  if failures:
    lines += ["## Failures", ""]
    for row in failures[:20]:
      k, seed, s7, s8, p7, p8, ds, dp, _ = row
      lines.append(
        f"- k={k} seed={seed}: sec |Δ|={ds:.3e} ({s7} vs {s8}); "
        f"priv |Δ|={dp:.3e} ({p7} vs {p8})"
      )
  else:
    # summarize ranges
    secs = [r[2] for r in rows]
    privs = [r[4] for r in rows]
    lines += [
      "## Summary (all pairs identical within tol)",
      "",
      f"- Security potential range (M7): [{min(secs):.6f}, {max(secs):.6f}]",
      f"- Privacy potential range (M7): [{min(privs):.6f}, {max(privs):.6f}]",
      f"- Max |sec_M7−sec_M8|: {max(r[6] for r in rows):.3e}",
      f"- Max |priv_M7−priv_M8|: {max(r[7] for r in rows):.3e}",
      "",
      "Identity holds: denominators are configuration-invariant for shared traces.",
      "",
    ]

  DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
  print(status)
  print("wrote", DOC)
  print("failures", len(failures), "/", N)
  if failures:
    for row in failures[:5]:
      print("fail", row)
    return 1
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
