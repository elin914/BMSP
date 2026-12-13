# Paper tables (v3, mix)

Runs per method (valid / total): alns_cp 90/90, alns_t120 30/30, batc 30/30, batc_cp 30/30, brkga_b30k 90/90, cpsat120 30/30, due_dev 150/150, edd_cp 30/30, gaga 90/90, la_cp 30/30, mix 150/150, obrkga_b30k 90/90, prop 90/90, prop_gbff 90/90, prop_t120 30/30, prop_top5 90/90, rcbs 150/150, relaxed 150/150, rkga_b30k 90/90, sima_cp 90/90, sima_eq 90/90, sst_cp 30/30, tabu_cp 90/90, tabu_eq 90/90

## Table 4. Experiment 1: mean E/T RPD (% of runs reaching the BKS number of batches)

| Evaluation | 30 × 3 | 30 × 6 | 60 × 3 | 60 × 6 | 120 × 3 | 120 × 6 |
|---|---|---|---|---|---|---|
| Mid-point of RCBS and bound (proposed) | 8.4 (100) | 7.7 (100) | 9.1 (100) | 3.8 (100) | 10.9 (80) | 6.1 (100) |
| RCBS schedule | 9.5 (100) | 8.0 (100) | 12.0 (100) | 8.2 (100) | 12.5 (88) | 9.8 (100) |
| Relaxed bound | 21.1 (100) | 8.9 (100) | 17.0 (100) | 6.1 (100) | 20.1 (80) | 7.9 (100) |
| Due-date dispersion | 32.0 (100) | 11.9 (100) | 28.3 (100) | 17.2 (100) | 30.9 (80) | 16.5 (100) |

- Friedman: chi2 = 44.2, p = 1.4e-09, instances = 30; mean ranks: mix 1.53, rcbs 2.23, relaxed 2.57, due_dev 3.67
- mix vs due_dev: better 28, equal 1, worse 1; Wilcoxon p = 3.5e-06, Holm 1.1e-05
- mix vs rcbs: better 20, equal 4, worse 6; Wilcoxon p = 0.0031, Holm 0.0062
- mix vs relaxed: better 23, equal 1, worse 6; Wilcoxon p = 0.006, Holm 0.0062

| mix vs | 30 jobs | 60 jobs | 120 jobs |
|---|---|---|---|
| due_dev | 8/1/1 | 10/0/0 | 10/0/0 |
| rcbs | 4/4/2 | 8/0/2 | 8/0/2 |
| relaxed | 7/1/2 | 9/0/1 | 7/0/3 |

## Table 5. Experiment 3: alternative configurations

| Method | 30 jobs: $\Delta B$ | hit | RPD | time | 60 jobs: $\Delta B$ | hit | RPD | time | 120 jobs: $\Delta B$ | hit | RPD | time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Framework, top-5 | 0.00 | 100 | 4.6 | 5 | 0.00 | 100 | 5.1 | 31 | 0.13 | 90 | 6.9 | 92 |
| Framework, top-1 | 0.00 | 100 | 8.0 | 4 | 0.00 | 100 | 6.2 | 28 | 0.13 | 90 | 7.8 | 86 |
| GA–GA (no CP) | 0.00 | 100 | 11.2 | 4 | 0.00 | 100 | 10.0 | 24 | 0.13 | 90 | 21.7 | 106 |
| SA + CP | 0.00 | 100 | 8.5 | 4 | 0.03 | 97 | 7.4 | 18 | 0.67 | 50 | 21.5 | 30 |
| Tabu search + CP | 0.00 | 100 | 8.5 | 7 | 0.07 | 93 | 9.8 | 24 | 0.57 | 63 | 13.9 | 43 |
| SA + CP, equal budget | 0.00 | 100 | 8.0 | 14 | 0.00 | 100 | 5.6 | 97 | 0.13 | 90 | 7.8 | 343 |
| Tabu search + CP, equal budget | 0.03 | 97 | 8.8 | 4 | 0.03 | 97 | 8.0 | 32 | 0.37 | 80 | 12.0 | 84 |
| Largest area + CP | 0.30 | 70 | 32.9 | 1 | 0.50 | 60 | 35.7 | 10 | 1.00 | 20 | 59.2 | 10 |
| EDD + CP | 1.50 | 20 | 12.9 | 3 | 2.10 | 0 | – | 10 | 6.30 | 0 | – | 10 |
| Smallest slack + CP | 1.30 | 10 | 36.9 | 4 | 2.10 | 10 | 67.1 | 10 | 4.80 | 0 | – | 10 |

- Friedman: chi2 = 210.9, p = 1.7e-40, instances = 30; mean ranks: prop_top5 1.68, sima_eq 2.78, prop 3.13, tabu_eq 4.55, sima_cp 5.10, tabu_cp 5.53, gaga 5.87, la_cp 7.70, edd_cp 9.20, sst_cp 9.45
- prop_top5 vs edd_cp: better 29, equal 0, worse 1; Wilcoxon p = 3.7e-09, Holm 2.6e-08
- prop_top5 vs gaga: better 30, equal 0, worse 0; Wilcoxon p = 1.7e-06, Holm 1e-05
- prop_top5 vs la_cp: better 30, equal 0, worse 0; Wilcoxon p = 1.9e-09, Holm 1.7e-08
- prop_top5 vs prop: better 24, equal 5, worse 1; Wilcoxon p = 1.8e-05, Holm 7.1e-05
- prop_top5 vs sima_cp: better 26, equal 2, worse 2; Wilcoxon p = 1.9e-05, Holm 7.1e-05
- prop_top5 vs sima_eq: better 19, equal 3, worse 8; Wilcoxon p = 0.19, Holm 0.19
- prop_top5 vs sst_cp: better 30, equal 0, worse 0; Wilcoxon p = 1.9e-09, Holm 1.7e-08
- prop_top5 vs tabu_cp: better 29, equal 1, worse 0; Wilcoxon p = 2.6e-06, Holm 1.3e-05
- prop_top5 vs tabu_eq: better 27, equal 0, worse 3; Wilcoxon p = 4.8e-05, Holm 9.7e-05

| prop_top5 vs | 30 jobs | 60 jobs | 120 jobs |
|---|---|---|---|
| edd_cp | 9/0/1 | 10/0/0 | 10/0/0 |
| gaga | 10/0/0 | 10/0/0 | 10/0/0 |
| la_cp | 10/0/0 | 10/0/0 | 10/0/0 |
| prop | 8/2/0 | 8/2/0 | 8/1/1 |
| sima_cp | 8/2/0 | 8/0/2 | 10/0/0 |
| sima_eq | 8/2/0 | 6/1/3 | 5/0/5 |
| sst_cp | 10/0/0 | 10/0/0 | 10/0/0 |
| tabu_cp | 9/1/0 | 10/0/0 | 10/0/0 |
| tabu_eq | 10/0/0 | 9/0/1 | 8/0/2 |

## Table 7. Methods from the literature

| Method | 30 jobs: $\Delta B$ | hit | RPD | time | 60 jobs: $\Delta B$ | hit | RPD | time | 120 jobs: $\Delta B$ | hit | RPD | time |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Framework, top-5 | 0.00 | 100 | 4.6 | 5 | 0.00 | 100 | 5.1 | 31 | 0.13 | 90 | 6.9 | 92 |
| Framework, 120 s | 0.00 | 100 | 3.8 | 11 | 0.00 | 100 | 3.8 | 121 | 0.10 | 90 | 7.2 | 121 |
| ALNS + CP, same budget | 0.20 | 80 | 9.4 | 13 | 0.00 | 100 | 5.3 | 86 | 0.20 | 87 | 5.6 | 482 |
| ALNS + CP, 120 s | 0.20 | 80 | 8.8 | 17 | 0.00 | 100 | 4.4 | 104 | 0.40 | 80 | 8.2 | 120 |
| CP-SAT model, 120 s | 0.00 | 100 | 0.0 | 120 | 0.00 | 100 | 10.6 | 120 | 0.90 | 50 | 52.5 | 120 |
| BATC + CP | 0.90 | 40 | 30.3 | 4 | 1.70 | 10 | 72.4 | 14 | 3.80 | 0 | – | 18 |
| BATC dispatching | 1.00 | 40 | 89.1 | 0 | 1.80 | 0 | – | 0 | 4.10 | 0 | – | 1 |

### Framework (top-5) vs literature methods

- Friedman: chi2 = 54.3, p = 9.9e-12, instances = 30; mean ranks: prop_top5 1.67, alns_cp 2.15, cpsat120 2.25, batc_cp 3.93
- prop_top5 vs alns_cp: better 19, equal 2, worse 9; Wilcoxon p = 0.29, Holm 0.29
- prop_top5 vs batc_cp: better 30, equal 0, worse 0; Wilcoxon p = 1.9e-09, Holm 5.6e-09
- prop_top5 vs cpsat120: better 18, equal 4, worse 8; Wilcoxon p = 0.00076, Holm 0.0015

| prop_top5 vs | 30 jobs | 60 jobs | 120 jobs |
|---|---|---|---|
| alns_cp | 8/2/0 | 7/0/3 | 4/0/6 |
| batc_cp | 10/0/0 | 10/0/0 | 10/0/0 |
| cpsat120 | 0/4/6 | 8/0/2 | 10/0/0 |

### Time-matched (120 s in total)

- Friedman: chi2 = 8.1, p = 0.017, instances = 30; mean ranks: prop_t120 1.62, alns_t120 2.08, cpsat120 2.30
- prop_t120 vs alns_t120: better 19, equal 3, worse 8; Wilcoxon p = 0.059, Holm 0.059
- prop_t120 vs cpsat120: better 18, equal 6, worse 6; Wilcoxon p = 0.00032, Holm 0.00064

| prop_t120 vs | 30 jobs | 60 jobs | 120 jobs |
|---|---|---|---|
| alns_t120 | 7/3/0 | 6/0/4 | 6/0/4 |
| cpsat120 | 0/6/4 | 8/0/2 | 10/0/0 |

## Table A1. Pairwise comparisons on the 30 instance means

| Experiment | Method | Compared with | Better | Equal | Worse | Holm-adjusted $p$ |
|---|---|---|---|---|---|---|
| Experiment 1 (Table 4) | Mid-point of RCBS and bound (proposed) | RCBS schedule | 20 | 4 | 6 | 0.006 |
| Experiment 1 (Table 4) | Mid-point of RCBS and bound (proposed) | Relaxed bound | 23 | 1 | 6 | 0.006 |
| Experiment 1 (Table 4) | Mid-point of RCBS and bound (proposed) | Due-date dispersion | 28 | 1 | 1 | < 0.001 |
| Experiment 2b (Section 5.4) | Best five groupings, 10 s each | Best grouping, 10 s | 25 | 5 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | Framework, top-1 | 24 | 5 | 1 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | SA + CP, equal budget | 19 | 3 | 8 | 0.194 |
| Experiment 3 (Table 5) | Framework, top-5 | Tabu search + CP, equal budget | 27 | 0 | 3 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | SA + CP | 26 | 2 | 2 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | Tabu search + CP | 29 | 1 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | GA–GA (no CP) | 30 | 0 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | Largest area + CP | 30 | 0 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | EDD + CP | 29 | 0 | 1 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-5 | Smallest slack + CP | 30 | 0 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-1 | GA–GA (no CP) | 29 | 1 | 0 | < 0.001 |
| Experiment 3 (Table 5) | Framework, top-1 | SA + CP, equal budget | 12 | 8 | 10 | 0.733 |
| Experiment 3 (Table 5) | Framework, top-1 | Tabu search + CP, equal budget | 20 | 3 | 7 | 0.003 |
| Literature (Table 7) | Framework, top-5 | ALNS + CP, same budget | 19 | 2 | 9 | 0.295 |
| Literature (Table 7) | Framework, top-5 | CP-SAT model, 120 s | 18 | 4 | 8 | 0.002 |
| Literature (Table 7) | Framework, top-5 | BATC + CP | 30 | 0 | 0 | < 0.001 |
| Literature, 120 s (Table 7) | Framework, 120 s | ALNS + CP, 120 s | 19 | 3 | 8 | 0.059 |
| Literature, 120 s (Table 7) | Framework, 120 s | CP-SAT model, 120 s | 18 | 6 | 6 | < 0.001 |
| Section 5.8 | HBFF packing | Space-first packing | 19 | 6 | 5 | 0.002 |
| Section 5.8 | BRKGA | OBRKGA | 15 | 6 | 9 | 0.130 |
| Section 5.8 | BRKGA | RKGA | 20 | 8 | 2 | < 0.001 |

Better / equal / worse: number of instances on which the method in the second column has a lexicographically better / equal / worse mean solution than the method in the third column. Two-sided Wilcoxon signed-rank tests; Holm adjustment within each block of rows with the same method.

## Table A2. Friedman tests on the 30 instance means

| Experiment | Methods | $\chi^2$ | $p$ | Mean ranks |
|---|---|---|---|---|
| Experiment 1 | 4 | 44.2 | < 0.001 | Mid-point of RCBS and bound (proposed) 1.53; RCBS schedule 2.23; Relaxed bound 2.57; Due-date dispersion 3.67 |
| Experiment 3 | 10 | 210.9 | < 0.001 | Framework, top-5 1.68; SA + CP, equal budget 2.78; Framework, top-1 3.13; Tabu search + CP, equal budget 4.55; SA + CP 5.10; Tabu search + CP 5.53; GA–GA (no CP) 5.87; Largest area + CP 7.70; EDD + CP 9.20; Smallest slack + CP 9.45 |
| Literature | 4 | 54.3 | < 0.001 | Framework, top-5 1.67; ALNS + CP, same budget 2.15; CP-SAT model, 120 s 2.25; BATC + CP 3.93 |
| Literature, 120 s | 3 | 8.1 | 0.017 | Framework, 120 s 1.62; ALNS + CP, 120 s 2.08; CP-SAT model, 120 s 2.30 |
| Genetic algorithms (Section 5.8) | 3 | 16.5 | < 0.001 | BRKGA 1.60; OBRKGA 1.88; RKGA 2.52 |

