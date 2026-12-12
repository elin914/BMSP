# Literature matrix

Compiled 2026-12-11 from index records and search-result abstracts (no full texts read). Citations follow the corrected versions in `references_check.md`.

Key:
- **[M]** = cited in the manuscript; **[N]** = candidate addition.
- `?` = could not be verified from the records seen.
- `n/a` = not applicable (method or survey reference).
- `(s)` = taken from a search-result snippet of the abstract only.

Abbreviations: Pm = identical parallel machines; Rm = unrelated parallel machines; 1 = single machine; p-batch = parallel batching; s-batch = serial batching; Cmax = makespan; TWT = total weighted tardiness; TT = total tardiness; TWCT = total weighted completion time; E/T = earliness/tardiness; LBBD = logic-based Benders decomposition; ALNS = adaptive large neighbourhood search; EMS = empty maximal spaces.

| Citation | Machine env. | Packing (1D/2D, rotation) | Families | r_j / d_j | Resource constraint | Objective | Method | Max size | Real data? | Relevance to our paper |
|---|---|---|---|---|---|---|---|---|---|---|
| **This paper** | Pm (barges), p-batch | 2D rectangles, 90° rotation | Incompatible | Both (time windows) | Single loading resource: no two batches start at the same time | Lexicographic: #batches, then ΣE+T | RKGA/BRKGA/OBRKGA (orthogonal-design init.) + EMS best-fit decoder + backward scheduling; CP Optimizer for the final schedule | ? (fill in) | Yes (Korean shipyard barge voyages) | — |
| [M] Bean (1994) ORSA JOC 6(2) | n/a | n/a | n/a | n/a | n/a | n/a | Random-key GA (origin) | n/a | n/a | Origin of the random-key encoding |
| [M] Chiang, Cheng, Fu (2010) C&OR 37(12) | Pm, p-batch | 1D (capacity type ?) | Incompatible | r_j (dynamic arrivals) and d_j | None | TWT | Memetic algorithm (new encoding for batch formation and sequence) | 4860 instances (max n ?) | No (wafer-fab diffusion motivated) | Families + release/due dates on parallel batch machines; GA-type method; 1D only |
| [M] Fowler & Mönch (2022) EJOR 298(1) | Survey of p-batch | Survey | Survey | Survey | Survey | Survey | Survey | n/a | n/a | Positions the problem class |
| [M] Gonçalves & Resende (2011) J Heur 17(5) | n/a | n/a | n/a | n/a | n/a | n/a | BRKGA framework (elite-biased crossover) | n/a | n/a | Basis of our BRKGA variant |
| [M] Hidri, Alqahtani, Gazdar, Ben Youssef (2021) Sustainability 13(16) 9277 | Pm (furnaces), **no batching** | None | No | r_j and delivery times | No-idle machines | Cmax (with delivery times) | ? (exact/heuristic; not seen) | 200 jobs, 8 machines | ? | Weak: non-batch, no packing. Reconsider citing it. |
| [M] Hu, Che, Ng, Deng (2024) C&OR 162, 106474 | Rm, p-batch | 2D rectangles, rotation allowed (s) | Not mentioned (?) | Both | ? | TT (s) | ALNS (11 removal / 7 insertion operators) + Skyline / Open Space packing | 48 instance categories (max n ?) | ? | **Closest competitor on the problem side** (2D + rotation + r_j/d_j + parallel batch). Differs: unrelated machines, no families, TT rather than E/T, no batch-count objective, no start-time resource |
| [M] Huertas & Van Hentenryck (2025) ORP 15, 100352 | s-batch with minimum batch size | 1D ? | ? | ? | ? | ? | 3 CP models vs 2 MIP models | ? | ? | CP modelling of batching; supports our CP stage |
| [M] Li & Zhang (2018) IJPE 196 | 1, p-batch | 2D rectangles (rotation ?) | No | None | None | Cmax | MIP; 4 single-sequence heuristics; BRKGA; hybrid bin loading | ? | ? | Origin of 2D-packing batch scheduling with BRKGA (single machine) |
| [M] Mönch, Zimmermann, Otto (2006) EAAI 19(3) | Pm, p-batch | 1D ? | Incompatible | r_j (unequal ready times) and d_j | None | TWT | ATC-type dispatching, look-ahead parameter tuned by machine learning | ? | No (semiconductor motivated) | Families + ready times on parallel batch machines |
| [M] Polyakovskiy, Makarowsky, M'Hallah (2017) GECCO, pp. 321–328 | 1 (bins cut sequentially = batches) | 2D guillotine bin packing (rotation ?) | No | d_j | None | Weighted E/T | CP heuristic (IBM CP Optimizer) vs agent-based heuristic | ? | No | E/T + 2D batching + CP Optimizer on a single machine |
| [M] Shahvari & Logendran (2016) IJPE 179 | Hybrid flow shop | Batching with desired lower bounds on batch size (no geometry) | Groups (group scheduling) | ? | Sequence-dependent setups | Bi-criteria (?: weighted WIP/completion time and tardiness) | Tabu-search / path-relinking variants that alternate batching and scheduling | ? | ? | Bi-criteria batching. Weak link to our lexicographic objective |
| [M] Soares & de Carvalho (2022) C&OR 139 | Pm | None | ? | ? | Resource-constrained (tooling / tool switching), setup times | ? | Hybrid BRKGA | ? | ? | BRKGA for resource-constrained parallel machine scheduling |
| [M] Uzsoy (1995) IJPR 33(10) | 1 (and Pm extensions), p-batch | 1D | Incompatible | d_j for Lmax | None | Cmax, Lmax, ΣwC | Exact polynomial algorithms and heuristics | n/a | No | Origin of the incompatible-families model |
| [M] Zhang, Shan, Zeng (2023) IEEE T-Rel 72(3) | Parallel p-batch (identical ?) | 2D rectangular bin packing (rotation ?) | Not mentioned | None | None | Cmax | MILP + improved BRKGA with orthogonal-design initial population (OBRKGA) + best-fit packing | ? | ? | **Methodological predecessor of our OBRKGA**. Differs: Cmax only; no families, time windows or server constraint |
| [M] Zipfel, M'Hallah, Buscher (2024) Omega 129, 103139 | Parallel 3D printers with machine capability (eligibility) | 2D packing | Incompatible items (part families) | None | None | Cmax | MIP + matheuristic (step-wise packing check) | MIP up to 100 items; matheuristic up to 150 | ? | Families + 2D + parallel machines; makespan only |
| [N] Huertas & Van Hentenryck (2025) IEEE TSM, DOI 10.1109/TSM.2025.3601510 | Pm, p-batch (semiconductor diffusion) | 1D (sizes ?) | Incompatible | ? | Batch synchronisation (jobs in a batch start and end together) | TWCT or Cmax (s) | New CP models (Redundant Synchronized; automaton-based in v4); solver-independent | ? | No | Latest CP for p-batch with families. Contrast with our use of CP Optimizer |
| [N] Ham, Fowler, Cakici (2017) IEEE TSM 30(4) 500–507 | Pm, p-batch | 1D non-identical sizes | Incompatible | r_j | None | ? | MIP and CP models; CP beats MIP and VNS within a time limit (per a secondary source) | ? | No | Early CP for p-batch with families + release dates |
| [N] Horn, Demirović, Yorke-Smith (2023) ICAPS 33, 171–179 | Homogeneous parallel coating machines | 2D shelf strip packing on "planetaries" (rotation ?) | **Yes**: same family and overlapping start windows (confirmed 2026-12-12 search) | Start time windows | ? | Makespan and number of batches (s) | Two-phase LBBD (assignment master; packing and scheduling subproblems) vs MILP and CP | ? | Industrial coating case (?) | **Closest on objective structure** (#batches + 2D + time windows + parallel machines). Exact method, no metaheuristic, no families |
| [N] Horn, Demirović, Yorke-Smith (2023) ICAPS 33, 491–499, "Solving the multi-choice two dimensional shelf strip packing problem with time windows" | (packing problem) | 2D shelf strip; item width depends on strip type | No | Time windows | ? | ? | Exact and heuristic methods | ? | Industrial partner | Companion packing-with-time-windows paper |
| [N] Cao, Lin, Zhou, Zhang (2020) IEEE/ASME TMECH 25(5) | Parallel batch processors | 1D ? | ? | r_j (dynamic arrivals) | ? | ? | Heuristic batching + surrogate-assisted symbiotic organisms search; RL parameter control | ? | No (semiconductor) | Surrogate-assisted metaheuristic for p-batch |
| [N] Nascimento, Silva, Antunes, Moniz (2024) EJOR 317(1) 92–110 | Parallel AM machines (type ?) | Irregular 2D nesting | ? | Both | ? | Cumulative tardiness | Two LBBDs (MIP/CP and CP/CP); problem-specific cuts | ? (benchmark set released) | ? | CP-based decomposition for 2D batching with due dates |
| [N] Polyakovskiy & M'Hallah (2021) Omega 102, 102311 | 1 | 2D bin packing | No | d_j | None | Weighted E/T | CP model; branch-and-check with CP or MIP master | ? | No | Exact JIT 2D batching; E/T objective like ours |
| [N] Gai & Zhou (2026) SSRN 6736045 (working paper) | Non-identical parallel AM machines (metal PBF), p-batch | 2D packing (rotation ?) | ? | d_j (r_j ?) | ? | Total E/T | Exact Benders decomposition + penalty-based E/T heuristic (PET) | ? | ? | **Closest on objective** (E/T + 2D + parallel batch). Preprint only |
| [N] Mao, Fu, Huang, Fang, Chen (2024) EJOR 317(3) 890–905 | 1 (AM) | 2D packing | No | None | None | Cmax | MILP; approximation algorithm; combinatorial Benders | ? | ? | Exact 2D batching benchmark (single machine) |
| [N] Zeng & Zhang (2022) IEEE T-Rel, DOI 10.1109/TR.2021.3128167 | 1, p-batch | 2D rectangular bin packing | ? | ? | ? | ? | ALNS | ? | ? | Single-machine precursor by the OBRKGA group |
| [N] Yu, Matta, Semeraro, Lin (2022) IFAC MIM 2022 | Rm (AM) | 2D nesting with alternative build orientations | No | d_j | ? | TT | MILP (TT instances only partly solved) | Small | No | Orientation choice (rotation analogue) + tardiness |
| [N] Zipfel, Arık, Buscher (2026) Int J Adv Manuf Technol, DOI 10.1007/s00170-026-18938-1 | Parallel AM machines | ? | ? | d_j | ? | ? (due-date based) | Hopfield neural network vs exact model and GA | 720 instances | ? | Recent due-date AM batching |
| [N] Uzunoglu, Gahm, Tuma (2025) C&OR 173, 106827 | Parallel s-batch | 1D capacity with arbitrary demands | Incompatible | ? | Sequence-dependent setups | ? | ML algorithm selection + 2 GAs (heuristic-seeded) | ? | Metal-processing case | GA for batching with families |
| [N] Hall, Potts, Sriskandarajah (2000) DAM 102(3) | Pm + one common server (setups), no batching | None | No | ? | **Single server** | Various regular objectives | Complexity results, polynomial algorithms | n/a | No | Theory behind our single loading-resource constraint |
| [N] Elidrissi, Benmansour, Hasani, Werner (2023) arXiv 2306.16669 | P2 + common server for loading and unloading | None | No | No | Single server | Cmax | Models / heuristics (?) | ? | No | Recent server-constrained parallel machine scheduling. A C&OR 167 (2024) 106638 version may exist (unverified) |
| [N] Leung & Wang (2001) IEEE TEC 5(1) 41–53 | n/a | n/a | n/a | n/a | n/a | n/a | Orthogonal GA with quantisation (orthogonal design for initialisation and crossover) | n/a | n/a | Basis of our orthogonal-design initialisation |
| [N] Gonçalves & Resende (2013) IJPE 145(2) 500–510 | n/a (2D/3D bin packing) | 2D/3D, maximal-space representation | n/a | n/a | n/a | #bins | BRKGA + placement procedure over maximal spaces | 858 instances | No | Basis of our EMS best-fit decoder |
| [N] Kweon, Kim, Kim, Kim (2026) C&OR 194, 107573 | Barges as vehicles (pickup and delivery) | 2D loading | n/a | Time windows (tidal, quay hours, requests) | Choice of quay (alternative quays) | ? | ? | ? | Korean shipyard (s) | **Same application domain** (barge transport of ship blocks with 2D loading). Routing view rather than batch scheduling |
| [N] He, Hong, Kim (2024) J Sched 27(5) 409–422 | Assembly bays (spatial scheduling) | 2D placement with rotation | No | Deadlines | Bay space | Late blocks + workload unfairness | Two-stage heuristic (bay and date, then coordinates and rotation) | 6 KSOE datasets | Yes (KSOE) | Korean shipyard 2D placement with rotation on real data |

## Notes on closest competitors

- **Hu et al. (2024, C&OR):**
  - Shared with our paper: 2D packing, rotation, release dates, due dates, parallel batch machines.
  - Differs: unrelated machines, a total-tardiness objective, no families, no batch-count objective, no single-server start constraint.
- **Zhang, Shan, Zeng (2023, IEEE T-Rel):**
  - Shared with our paper: the OBRKGA and best-fit packing on parallel batch machines.
  - Differs: makespan only, with no families, time windows or server constraint.
- **Horn et al. (2023, ICAPS):**
  - Shared with our paper: minimises the number of batches and makespan with 2D shelf packing and time windows on parallel machines.
  - Differs: solved exactly by LBBD; not E/T; no families; no rotation (?).
- **Gai & Zhou (2026, SSRN) and Polyakovskiy & M'Hallah (2021):**
  - Shared with our paper: an E/T objective with 2D batching.
  - Differs: Gai & Zhou is a non-identical-machine AM setting and only a preprint; Polyakovskiy & M'Hallah is single-machine.
- **No work found that combines all of** (i) incompatible families, (ii) 2D packing with rotation, (iii) release and due dates, (iv) a single loading-server constraint on batch start times, and (v) a lexicographic #batches-then-E/T objective.


## Updates 2026-12-12
- Horn et al. (2023): items share a batch only if same family and start windows overlap; objective = makespan and number of planetaries (batches); two-phase LBBD.
- Kweon, O., Kim, J., Kim, B.-I., Kim, S. H. (2026), C&OR 194, 107573 (Oct 2026): authors confirmed via TRID record; many-to-many PDPTW with 2D loading for shipbuilding blocks, alternative quays.
- Ham et al. (2017) IEEE TSM 30(4) (Nov 2017): CP beats two MILP models and VNS within a time limit for p-batch with release times, non-identical sizes and incompatible families (per ASU record and Yang et al. 2021 citation); authors/pages to confirm on the DOI page.
