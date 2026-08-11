#!/usr/bin/env python3
"""Fail if paired-delta labels contradict the declared sign conventions.

Primary M7/M8 convention: Δ = NRL(M7) − NRL(M8); positive favors M8.
I3 tipping convention: Δ_I3 = NRL(M7) − NRL(I3); positive favors I3.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "results"

BAD_PATTERNS = [
  (re.compile(r"M8\s*[−\-]\s*M7.*positive favors M8", re.I), "reversed M8−M7 label with positive-favors-M8"),
  (re.compile(r"M8\s*minus\s*M7.*positive favors M8", re.I), "reversed M8-minus-M7 label"),
  (re.compile(r"mean_diff_M8_minus_M7", re.I), "CSV header mean_diff_M8_minus_M7"),
  (re.compile(r"M8_minus_M7.*comb", re.I), "M8_minus_M7 combined delta column"),
  # Education tipping surface must not claim M8 when the contrast is I3
  (re.compile(
    r"education_tipping_surface\.pdf[\s\S]{0,400}M7\s*[−\-]\s*M8.*positive favors M8",
    re.I,
  ), "Figure S2/tipping surface labeled M8 instead of I3"),
  (re.compile(
    r"tab:S4[\s\S]{0,300}NRL_\{?M7\}?\s*-\s*NRL_\{?M8\}?",
    re.I,
  ), "Table S4 caption uses M8 instead of I3"),
  (re.compile(
    r"I3 vs\.\ M7 education tipping[\s\S]{0,200}NRL_\{?M7\}?\s*-\s*NRL_\{?M8\}?",
    re.I,
  ), "Table S4 caption uses M8 instead of I3"),
]

SCAN_SUFFIXES = {".tex", ".py", ".csv", ".md", ".bib"}


def scan_file(path: Path) -> list[str]:
  try:
    text = path.read_text(encoding="utf-8", errors="ignore")
  except OSError:
    return []
  issues = []
  for pat, msg in BAD_PATTERNS:
    for m in pat.finditer(text):
      line = text.count("\n", 0, m.start()) + 1
      issues.append(f"{path}:{line}: {msg}: {m.group(0)[:80]!r}")
  return issues


def main() -> int:
  roots = [PAPER, ROOT]
  skip = {
    "check_sign_convention.py",
    ".git",
    "node_modules",
    "elsarticle_backup",
    "SIMPAT_EM_SOURCE_PACKAGE",
    "archive_pre_education_gate_20260717",
  }
  issues: list[str] = []
  for base in roots:
    if not base.exists():
      continue
    for path in base.rglob("*"):
      if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
        continue
      if any(s in path.parts for s in skip):
        continue
      issues.extend(scan_file(path))

  # Required positive checks on supplement source
  supp = PAPER / "supplementary.tex"
  i3_delta_patterns = (
    r"NRL(\mathrm{M7})-\mathrm{NRL}(\mathrm{I3})",
    r"NRL(M7)-NRL(I3)",
    r"\mathrm{NRL}(\mathrm{M7})-\mathrm{NRL}(\mathrm{I3})",
    r"\mathrm{NRL}_{M7}-\mathrm{NRL}_{I3}",
    r"NRL_{M7}-NRL_{I3}",
  )
  if supp.exists():
    st = supp.read_text(encoding="utf-8")
    compact = st.replace(" ", "")
    if not any(p in st or p.replace(" ", "") in compact for p in i3_delta_patterns):
      issues.append(f"{supp}: missing Δ_I3 = NRL(M7)-NRL(I3) definition")
    if "positive favors I3" not in st and "positive $\\Delta$ favors I3" not in st:
      issues.append(f"{supp}: missing 'positive favors I3' for tipping surface")
    if re.search(r"fig:S2[\s\S]{0,200}favors M8", st):
      issues.append(f"{supp}: Figure S2 caption still says favors M8")

  if issues:
    print("SIGN CONVENTION CHECK FAILED:")
    for i in issues:
      print(" -", i)
    return 1
  print("SIGN CONVENTION CHECK OK")
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
