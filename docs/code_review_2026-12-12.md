# Independent correctness review — bmsp `paper/revision` (core code)

Scope: model/models/{groupers,schedulers,scheduling_sequencers,grouping_sequencers,integrated_schedulers}.py,
model/{pilots,run_v2,run_case,real_v2,exact_cpsat,validate,analyze_v2,paper_figures}.py. No repository file was
modified and no git state was changed. Test scripts are in `/tmp/claude-0/s/064723895396/scratchpad/t/` and were run
from `/home/user/bmsp/model` (at most 30 jobs, CP limits of 1.5 s or less, `Workers=1` where I could set it).

**Bottom line:** I found no bug in the core algorithms that produces infeasible solutions or wrong objective
values. HBFF/EMS, RCBS, the CP model, `assign_machines`, the real-data calendar semantics and the exact model all
passed brute-force or cross-solver checks. The findings below are about fair comparison, reporting and latent
risks, ranked by severity.

---

## Findings (ranked)

### F1 — Exp. 3 baselines SA and Tabu get fixed, unequal search budgets (fairness; **affects results**)
- `model/models/grouping_sequencers.py:324` (SA `max_iter = 10000`, serial `worker_fitness_calculation`, no cache);
  `:390-391` (Tabu `max_iter = 1000`, `num_neighbors = 50`, about 50,000 parallel evaluations);
  `model/run_v2.py:109-110` (`sima_cp`/`tabu_cp` = `m_rule_cp('SimA'/'Tabu')`, with no budget or time argument);
  `model/pilots.py:93` (`n_eval` reads `n_evaluations`, which SA and Tabu never set, so the column is empty).
- What is wrong: in `exp3`, `prop` (OBRKGA, early stop after 30 generations) uses about 30k–100k evaluations
  (exp1.csv: 80,954 for 60×3, seed 42) on a 4-process pool. SA gets exactly 10,000 serial evaluations and Tabu gets
  50,000. The comparison is therefore neither at equal evaluations nor at equal time, and the CSV cannot show the
  budget for SA/Tabu. `docs/code_audit.md` §8 marks this as still to do, but `run_v2.py` does not do it.
- Scenario: `python model/run_v2.py exp3` → the SA row on 120×3 stops after 10k evaluations while `prop` runs until
  30 generations pass without improvement. Any "GA beats SA/Tabu" conclusion mixes the algorithms' quality with the
  size of their budgets.
- Fix: give SA and Tabu `param['max_evaluations']` (or `time_limit`) set to the GA's `n_eval` (or `P1_time`) on the
  same instance, set `self.n_evaluations` in both, and report it.

### F2 — The scalar GA fitness `10000·#batches + E/T` is lexicographic only while E/T < 10000; `top_k_groupings` and run_v2 top-k rely on it without a guard (**latent**; would affect results on larger or looser instances)
- `model/models/groupers.py:15-16`; `model/models/integrated_solver.py:20`; `model/pilots.py:112-122`
  (`best_bins` is taken from the first ranked entry, and only `> best_bins` is skipped); `model/run_v2.py:65`
  (picks the best candidate by `et` only).
- What is wrong: if a grouping with fewer batches has E/T above 10000·Δbins, it ranks behind one with more batches.
  The GA then prefers more batches. `top_k_groupings` sets `best_bins` from the first entry (the larger count) and
  still admits the fewer-batch groupings (they are not `>`), so the candidates mix batch counts. `m_ga_cp` then picks
  by E/T alone and can report a solution that is not lexicographically best.
- Reproduction (`t/t_topk.py`, 20 jobs, stub cache whose fewer-batch grouping has E/T 12000):
  `candidates (bins, scalar fitness): [(10, 100116), (9, 102000)]`. The first candidate has 10 batches although a
  9-batch grouping is in the list.
- Current data does not trigger it: maximum E/T is about 1.8k (exp1 120×3: 1810; case study: 1856).
  `code_audit.md` already flags the weight, but nothing asserts it.
- Fix: compare `(n_batches, E/T)` tuples (or use W > n·(T̄+max p), as `docs/formulation.md` says). In
  `top_k_groupings`, keep only `len(batch_list) == min_bins` with `min_bins` taken over all scanned entries. In
  `run_v2`, select by `(bins, et)`. Add `assert ET < 10000` until then.

### F3 — `pilot_cp` gives top-k less CP time than top-1 when fewer than k distinct groupings exist (pilot fairness; minor; biased against top-k)
- `model/pilots.py:166, 182, 194-195`: each candidate always gets `short` = 2 s, and `top{k}_short = min(cp_vals[:k])`.
- Scenario (from `results/v2_pilots/cp_20261211_151853.csv`): 7 of 24 rows have `n_cands < 5`, and 13 of 24 have
  `n_cands < 10`. For n=120 f=6 p=1 seed=44, `n_cands = 1`, so "top5_short" is a single 2-s solve compared with a
  10-s k1 (749 vs 734). The comparison behind D14 ("same total CP time") is not at equal time in those rows. This
  is conservative for top-k. `run_v2.py:63` and `run_case.py:46` correctly use `total/len(cands)`.
- Fix: use `limit = total / len(cands)`, as run_v2 does.

### F4 — `pilot_exact` reports `prop_time` as GA time only (reporting; minor)
- `model/pilots.py:311`: `'prop_time': info['P1_time']` leaves out the 10-s k1 CP, the 5 × 2-s top-5 CP solves and
  the top-k extraction. `exact_time` includes all of the exact model's time.
- Scenario: exact_full CSV shows `prop_time` 1.1–3.5 s next to `exact_time` 0.08–60 s. The proposed method actually
  used about 20 s more.
- Fix: add the elapsed CP time (`cp_solve` returns it) and the extraction time.

### F5 — Exact model: a non-optimal stage 1 silently restricts stage 2 (latent; minor)
- `model/exact_cpsat.py:110-133`: if stage 1 stops `FEASIBLE`, `n_bins` may not be the minimum, yet
  `sum(y) == n_bins` is enforced. `et_bound` is then a bound only for that batch count. Only `status1` shows this.
  All 30 exact_full rows have `status1 = OPTIMAL`, so no current result is affected.
- Fix: also report stage 1's `BestObjectiveBound()`, and mark the result "exact" only when `status1 == OPTIMAL`
  (and `status2 == OPTIMAL` for E/T).

### F6 — The validator's E/T check uses the cached `batch.due_date_list` and is tautological for CP solutions (latent; minor)
- `model/validate.py:55-57, 121`: E/T is recomputed from `batch.due_date_list` and `batch.end_time`, which are the
  same attributes the solvers used to compute the reported value. A stale or wrong `due_date_list` passes.
- Reproduction (`t/t_validate.py`): set `bl[0].due_date_list` to wrong values, report the matching (wrong) total →
  `NOT DETECTED (true 198 vs reported 188)`. No current code path makes the list stale, since
  `update_by_placed_job_list` is always called.
- Fix: `sum(abs(b.end_time - pj.job.due_date) for b in batch_list for pj in b.placed_job_list)`.

### F7 — `analyze_v2` and figures: best known solution (BKS) includes invalid runs; RPD is conditional on hitting the BKS batch count (metric; minor)
- `model/analyze_v2.py:32-34`: the BKS is taken over all rows, not only `valid` rows (all current rows are valid).
- `:38` and `model/paper_figures.py:41`: RPD_ET is averaged only over runs that hit the BKS batch count. Methods are
  therefore compared on different subsets of runs, and a method that needs more batches can look better, or vanish
  from fig_exp1 (NaN bar). Current example: exp1 120×3 hit rates are 88% (prop) and 80% (surrogates).
- `:65`: the Wilcoxon p-values (ref vs each method) are not corrected for multiple comparisons.
- Fix: compute the BKS from valid rows; report RPD on matched instances, or report Δbins next to RPD; apply a Holm
  correction.

### F8 — The `valid` flag in top-k runs covers only the chosen candidate (minor)
- `model/run_v2.py:63-67`: `res = dict(best, ...)` keeps only the best candidate's `valid`.
  `model/pilots.py:306`: top-5 validity is not recorded. `run_case.py:47-48` does this correctly (`valid &= ok`).
- Fix: AND the validity over all candidates.

### F9 — real_v2 calendar and maintenance are truncated at `inst.horizon`, while the CP domain extends to horizon+200 (latent; minor)
- `model/real_v2.py:116, 123-124, 132, 152`: holidays and maintenance days are kept only for `0 ≤ rel ≤ horizon`
  (horizon = max due + 60), but the CP allows start and end up to `horizon + 200`. A batch placed after `horizon`
  sees every day as a working day with no maintenance. The CP and `validate_real` use the same truncated sets, so the
  validator would not notice.
- The calendar data covers only 2013 (Excel serials 41275–41639). For the 2013-11-01 window, any day after
  2013-12-31 counts as a working day.
- Fix: build the calendar and maintenance over `[0, H)`, and warn when the calendar data ends before `H`.

### F10 — The default entry point still runs the deprecated real-data models (latent)
- `model/config.py:28-29` (`scheduler='RBW'`, `integrated_scheduler='RCP'`) and `model/main.py:35` (`load_data`) run
  the models that `docs/decisions.md` D13 lists as defective: calendar unit mismatch, RBW end off by one day, and RCP
  forbidding only the start on hard days (`integrated_schedulers.py:251-252`). The v2 runners override this through
  `make_cfg`, so no v2 result is affected.
- Fix: default to BW/CP, or remove or guard RBW/RCP/`load_data`.

### F11 — `fig_cp_gain` double-counts identical runs (minor)
- `model/paper_figures.py:86-89` concatenates exp1 and exp3 `prop` rows. Seeds 42–44 on the same instances, with the
  same deterministic GA, appear in both files, so those runs are weighted twice.
- Fix: `drop_duplicates(['n', 'f', 'problem', 'seed'])` before averaging.

---

## Checked and found correct

1. **HBFF/EMS** (`groupers.py`): brute-force test `t/t_ems.py` on 300 random instances (bins 10×10, 8×6, 12×7;
   5–25 jobs; 1–3 families; mixed orientations; 4,488 placements) checked each placement against all maximal empty
   rectangles computed on the grid.
   - 0 overlaps and 0 jobs outside the bin, including the new-batch rotation path.
   - Every stored EMS is free and maximal.
   - No maximal empty rectangle with area ≥ the family's minimum remaining job area is missing.
   - Identical EMS are kept once.
   - `ems_idx` is always the same object in sorted order and in stored order: the stored list is always re-sorted by
     area after placement and after pruning, and Python's sort is stable (0 mismatches).
   - The min-area pruning is a valid necessary condition: the minimum only grows as jobs leave the family, and only
     same-family batches are pruned.
2. **RCBS** (`BackWardScheduler` + LDD/EDD/MB): `t/t_rcbs.py`, 3,000 random batch lists × 3 orders, 1–5 machines,
   up to 25 batches, including push cases.
   - 0 machine overlaps, 0 release violations, 0 duplicate starts, length = p every time.
   - Reported fitness equals Σ|C−d_j| exactly, and reruns are deterministic.
   - No state leaks between calls: `start_time_list` comes only from the current call's `schedule_list`, and every
     batch is overwritten. `CPIntegratedScheduler` reruns RCBS before every solve, so repeated CP solves on the same
     Batch objects (pilot_cp: candidates, then k1_old/k1_10/k1_20) always warm-start from RCBS, not from the
     previous CP solution.
3. **CP model** (`CPIntegratedScheduler`, v2 options):
   - `jit_cost_function`: both `get_value` and the solved `end_eval` equal Σ|e−d| (including e below or above every
     due date, and duplicate due dates). `CpoSegmentedFunction((-k, cost(d_min)), ...)` matches docplex semantics
     (initial slope, value at x0).
   - Cross-check `t/t_cp_vs_sat.py` against an independent CP-SAT model on 5 fixed groupings (12–30 jobs): optima
     9/9, 14/14, 52/52, 83/83, and 96 vs 97 (CP-SAT only feasible within 3 s). All CP solutions validated.
   - The wide horizon is at least the heuristic's last end and contains the warm start.
   - `assign_machines` (greedy by start time, interval colouring) always succeeds when the pulse load is ≤ m. It uses
     half-open intervals, the same as the validator and RCBS (slack ≥ 0).
   - Times are written back and the fitness recomputed. The fallback reruns the best heuristic.
4. **top_k_groupings / fairness**:
   - Groupings are made distinct by the frozenset of job-id sets, which is exactly what CP sees.
   - run_v2 and run_case split CP time as total/len(cands). Extraction time is included in `p2_time`.
   - The top-1 grouping equals `cands[0]`.
   - (See F2 and F3 for the caveats.)
5. **real_v2**:
   - `forbid_end` tests F(end−1). Test: holiday 10, start 8, p = 2 → end 11 is forbidden with `forbid_end` but
     allowed without it. `forbid_start` forbids a start on a holiday (test). Intensity 100/0 with granularity 100
     makes the length equal to p working days.
   - `validate_real` checks `start ∉ hol`, `end−1 ∉ hol` and `working_end == end`, which is the same semantics.
   - Maintenance serials 41439/41470 are 2013-06-14 and 2013-07-15, inclusive (32 pulses). Due dates, releases,
     holidays and maintenance all use the same `base`.
   - `assign_with_maintenance` is equivalent to the pulse capacity.
   - The length-3 gap markers with `no_overlap` are equivalent to sorted start differences ≥ 3.
   - Data: B_BB suffixes are only 1, 2 and 3. The 10 duplicate keys are all B_BB pair keys, and
     `drop_duplicates('prefix')` removes the duplicates.
6. **exact_cpsat**:
   - The symmetry breaking (b ≤ j together with y_b ≥ y_{b+1}) is valid: renumber batches by their smallest job index.
   - Rotation is modelled, and packing is per batch: NoOverlap2D on optional intervals, with `XE = X + w`
     unconditional.
   - Release, Cumulative(m), distinct starts (NoOverlap of unit intervals), C_j = E_b and |C−d| match the problem.
   - In OR-Tools 9.15, `Minimize` clears the previous objective.
   - Stage 2 fixes Σy = n_bins.
   - The validator passed the exact solutions.
7. **validate.py** catches job overlap, out-of-bin placement, release violations, machine overlap, duplicate starts
   (tested on its own) and a wrong reported fitness (`t/t_validate.py`). `analyze_v2`'s BKS is lexicographic, since
   bins·10⁶ + E/T is lexicographic while E/T < 10⁶.
8. **GA budget**:
   - `n_evaluations` is reset before `initialize_population`, OBRKGA's OED evaluations are added to it, and cache
     hits are not counted.
   - Observed at budget 30,000 (oed pilot): BRKGA 30,750 vs OBRKGA 30,354–30,804, so the overshoot is at most one
     generation (< 3%).
   - All three GAs use the same 4 heuristic seeds and the same early stop (30 generations). RKGA's fixed 0.5
     crossover and BRKGA's tournament parent 2 are documented design choices, not bugs.
