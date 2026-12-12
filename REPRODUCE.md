# Reproducing the computational results

This file describes how to reproduce the experiments of the revised manuscript on two-dimensional parallel batch machine scheduling with time windows and a loading-resource constraint (branch `paper/revision`).

## Requirements
- Python 3.11 or later
- `pip install -r requirements.txt` (numpy, pandas, openpyxl, docplex/cplex for CP Optimizer, ortools for the exact model)
- The pip `cplex`/`docplex` packages are the IBM Community Edition, which limits problem size. The models used here (scheduling a fixed grouping) stay within the limit for the instance sizes of the paper.

Check the installation (about one minute; every solution is validated):
```bash
python model/run_checks.py
```
```bash
python model/run_checks_v2.py
```

## Instances
- Generated instances: `data/instances_v2/n{jobs}_f{families}_p{problem}.json` (30 files: 30/60/120 jobs × 3/6 families × 5). They are produced by `python model/export_instances.py` from fixed seeds; `run_checks_v2.py` verifies that the generator reproduces the files.
- Real-data-based instances: 60-day windows of 2013 built by `model/real_v2.py` from `data/data.xlsx` and `data/data2.xlsx` (preprocessing rules and assumptions are documented in the module docstring and in `docs/case_study/data_audit.md`).

## Experiments
All runners append one row per run to a CSV and skip runs that are already in the file, so they can be interrupted and resumed. Every final solution is checked by an independent validator (`model/validate.py`, `real_v2.validate_real`), recorded in the `valid` column.

| Paper section | Command | Output |
|---|---|---|
| Exp. 1: evaluation of groupings | `python model/run_v2.py exp1 --methods prop sur_relaxed sur_due_dev --seeds 5` | `results/v2/exp1.csv` |
| Exp. 2 (appendix): GA variants, equal budget | `python model/run_v2.py exp2 --seeds 5` | `results/v2/exp2.csv` |
| Exp. 3: comparison of configurations | `python model/run_v2.py exp3 --seeds 5` | `results/v2/exp3.csv` |
| Exp. 4: small instances vs exact | `python model/pilots.py exact_full` | `results/v2_pilots/exact_full_*.csv` |
| Case study | `python model/run_case.py --seeds 3` | `results/v2/case.csv` |

Summaries (best-known-solution based measures, Friedman and Wilcoxon tests):
```bash
python model/analyze_v2.py results/v2/exp3.csv --ref prop
```

Run-time comparisons (Exp. 3) are meaningful only when all methods run on the same machine.

## Code map
- `model/models/grouping_sequencers.py`: RKGA/BRKGA/OBRKGA (evaluation budget, fitness cache), SA, tabu search
- `model/models/groupers.py`: HBFF (`AdjustedBFFPacker`), space-first variant (`GlobalBFFPacker`), surrogate objectives
- `model/models/schedulers.py`: RCBS (`BackWardScheduler`)
- `model/models/integrated_schedulers.py`: CP model for a fixed grouping
- `model/exact_cpsat.py`: exact CP-SAT model of the full problem (lexicographic, two steps)
- `model/real_v2.py`: real-data instances and the CP model extended with calendars, spacing and maintenance
- `model/pilots.py`: pilot studies used to design the experiments (`docs/progress_report.md`)
