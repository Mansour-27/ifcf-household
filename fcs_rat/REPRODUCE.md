# Reproduce tables and figures

This repository contains the simulation research data (source code, seeds, configurations, outputs, analysis scripts, and checksums) for the IFCF household cybersecurity study. The manuscript sources are maintained separately and are not included here.

## Prerequisites
Python 3.10+; `matplotlib` and `numpy` as pinned in `requirements.txt` (PDF fonts: `pdf.fonttype=42`).

## 1. Verification (optional if unit tests are not shipped)
```bash
cd fcs_rat
python scripts/run_verification_tests.py
# Expect PASS for susceptibility_scale and weight_sweep_math when available
```
If this step fails because unit-test fixtures are absent from this package, continue with the audits and checksum verification below using the archived results.

## 2. Audits
```bash
python scripts/audit_weight_sweep_math.py
python scripts/audit_morris_accounting.py
python scripts/audit_susceptibility_parameter.py
```

## 3. Primary ablation (already archived)
```bash
python scripts/run_ablation.py --replications 500 --profile P1 --scenario combined
# seed_base=42 → results/raw/ablation_replications.csv
```

## 4. Derived analyses (no re-sim unless noted)
```bash
python analysis/generate_metrics_tex.py
python analysis/generate_figures.py
python scripts/run_weight_sweep.py
python analysis/summarize_mechanism_N500.py
python analysis/generate_profile_table_tex.py
python analysis/generate_morris_tables.py
```

## 5. Morris screening
```bash
python -u scripts/run_morris.py
# r=40, k=17, panel N=100, design seed 424242
```

## 6. Checksums
```bash
python scripts/make_checksums.py
# → results/SHA256SUMS
```
Compare against the published `SHA256SUMS` files in this repository.

## Traceability
| Artifact | Source | Seed/config |
|----------|--------|-------------|
| `ablation_replications.csv` | `run_ablation.py` | seed_base=42 |
| `weight_sweep.csv` | `run_weight_sweep.py` | rational NRL from raw losses |
| `mechanism_ablation_N500.csv` | `run_mechanism_ablation.py` | same P1 panel |
| `morris_points.csv` | `run_morris.py` | design 424242, r=40 |
| `generated_*.tex` | analysis scripts | macros for tables |
