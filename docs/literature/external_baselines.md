# External baselines: what we can re-implement

Compiled 2026-12-12. Updated the same day after network access was opened.

Purpose: choose one or more published algorithms to re-implement as an external baseline, record the method detail for each, and check our BATC baseline (`model/baselines.py`) against the published formulas.

Markers used below:

- **[READ]** = I read it in a full text, with the URL given.
- **[ABSTRACT]** = only the abstract was read, with the source given.
- **[INFERRED]** = my reading or assumption, not stated in a source.

## 0. What could be read

All downloads were made with curl and are saved in `/tmp/claude-0/s/064723895396/scratchpad/papers/`. They are outside the repository.

The WebFetch tool still failed at DNS for every host. ScienceDirect returned HTTP 403. A Cloudflare or bot-check page blocked SSRN, core.ac.uk, academia.edu, ojs.aaai.org and NUS ScholarBank (403). I did not try to get around those checks.

| Item | Status | Source actually read |
|---|---|---|
| BATC-II formula, time-window procedure, parameter settings | **[READ]** in four open papers that restate Mönch et al. (2005). The 2005 paper itself is closed (OpenAlex and Semantic Scholar: closed). | Chiang, Cheng, Fu (2010) C&OR accepted manuscript: `https://web.ntnu.edu.tw/~tcchiang/publications/Chiang%20et%20al.%20(COR10)-unedited.pdf`. Mönch & Habenicht (2003) WSC: `https://www.informs-sim.org/wsc03papers/167.pdf`. Sobeyko & Mönch (2011) WSC: `https://www.informs-sim.org/wsc11papers/180.pdf`. Tan, Mönch, Fowler (2014) WSC: `https://informs-sim.org/wsc14papers/includes/files/222.pdf` |
| Mönch, Zimmermann, Otto (2006) EAAI; Balasubramanian et al. (2004) IJPR | Not read (closed; no open copy found) | — |
| Tewari (ASU thesis) | Not read. The ASU file URL now returns 404; the core.ac.uk copy is behind Cloudflare. | — |
| Hu, Che, Ng, Deng (2024) C&OR 162, 106474 | **Not read.** Closed (OpenAlex, Semantic Scholar). No preprint, thesis or code found on arXiv, GitHub, OpenAlex or Semantic Scholar. ScienceDirect returned 403. | Only metadata. Authors per OpenAlex: Hu (Zhejiang Univ. of Technology), Che and Ng (NUS), Deng (Xiamen Univ.). |
| Predecessors by the same group | [ABSTRACT], via Semantic Scholar API | Che, Hu, Zhang, Lim (2021) C&OR 130, 105245; Hu, Che, Zhang (2022) C&OR 144, 105847 |
| Zeng & Zhang (2022) IEEE T-Rel 71(1), DOI 10.1109/TR.2021.3128167 | [ABSTRACT], via OpenAlex. Full text closed. | `https://api.openalex.org/works/doi:10.1109/TR.2021.3128167` |
| Gai & Zhou (2026) SSRN 6736045 | [ABSTRACT] (full abstract), via Crossref. SSRN pages are behind Cloudflare, so neither the abstract page nor the PDF could be fetched. | `https://api.crossref.org/works/10.2139/ssrn.6736045` |
| Zhang, Shan, Zeng (2023) IEEE T-Rel 72(3), DOI 10.1109/TR.2022.3201333 | [ABSTRACT] (full abstract), via OpenAlex. Closed; no open copy found. | `https://api.openalex.org/works/doi:10.1109/TR.2022.3201333` |
| Horn, Demirović, Yorke-Smith (2023) ICAPS 33, 171–179 | **[READ] full text**, TU Delft green-OA copy | `https://repository.tudelft.nl/file/File_90afec03-6996-41a4-88a4-31485dc2d915` |

## 1. Recommendation in brief

1. **Primary external baseline: time-window dispatching with the BATC-II batch index (Mönch et al. 2005 line).** The formulas are now verified from four open sources (Section 2).
   - Our `model/baselines.py` has the **ready-time term with the wrong sign**.
   - It also forms only one greedy batch per family, where the literature enumerates candidate batches.
   - Both need fixing before we can call it BATC-II (Section 3).
2. **Hu et al. (2024) ALNS:** still not re-implementable. No text, preprint or code exists in open sources. Ask the authors, or use library access.
3. **Gai & Zhou (2026):** the abstract now confirms a MILP, a combinatorial Benders decomposition, and the PET heuristic, but gives no algorithmic detail. Not re-implementable.
4. **Zhang, Shan, Zeng (2023):** abstract only. We cannot verify our OBRKGA against theirs; library access is needed.
5. **Horn et al. (2023):** full text read. It is the closest published work on objective structure (number of batches plus makespan, families, time windows, 2D packing, parallel machines), but it is an exact method on small instances. Use it for positioning, not as a baseline (Section 7).

## 2. BATC-II and the time-window procedure, as published [READ]

**Sources.** All four quote Mönch, Balasubramanian, Fowler, Pfund (2005), C&OR 32, 2731–2750, which I could not read:

- Chiang, Cheng, Fu (2010), Section 4.7, eqs. (2)–(3). This is the accepted manuscript at web.ntnu.edu.tw.
- Sobeyko & Mönch (2011), Section 3.1, eqs. (2)–(3).
- Tan, Mönch, Fowler (2014), Section 3.2, eqs. (16)–(17).
- Mönch & Habenicht (2003), Sections 3.1–3.2, eqs. (2)–(5). This is the earlier dynamic version from Mönch's group.

### 2.1 Procedure (verbatim steps, Sobeyko & Mönch 2011, Section 3.1; same in Tan et al. 2014)

1. "When the single machine becomes available at time t, only jobs with ready times smaller than t + Δt are considered. We use the set J̃_f(t) := {j | r_j ≤ t + Δt, s(j) = f} for each family … We sequence all jobs within J̃_f(t) with respect to the ATC dispatching rule in non-increasing order."
2. "Then, we consider only the first thresh jobs from the sorted list to form batches. The resulting set is called Ĵ_f(t)."
3. "Consider all batches formed by jobs of the set Ĵ_f(t). Each of these potential batches is assessed using the BATC-II batching rule (Mönch et al. 2005)."
4. "The batch with the largest BATC-II index is chosen among the different families."
5. "The time t' ≤ t + Δt of the next event is calculated, i.e., a machine becomes available or a new job has arrived. Go to Step 1 when there are still jobs not sequenced, otherwise Stop."

Chiang et al. (2010) describe the same procedure for parallel machines: "each time when a machine becomes available at time t …". They write "All possible combinations (batches) of these jobs are then formed and are assigned priority indices by Mönch et al.' proposed BATC-II rule … the best batch (with the largest BATC-II index) is scheduled onto the machine."

### 2.2 Batch index BATC-II (consistent in all three sources)

Chiang et al. (2010), eq. (3), read from the rendered page:

I_BATC-II(t) = Σ_{ij∈B_kj} (w_ij / p_j) · exp( −( d_ij − p_j − t + (r_k − t)⁺ )⁺ / (k·p̄) ) · min( |B_kj| / B , 1 )

Sobeyko & Mönch (2011), eq. (3), and Tan et al. (2014), eq. (17):

I_b(t) = Σ_{j∈b} (w_j / p_f) · exp( −( d_j − p_j − t + (r_b − t)⁺ )⁺ / (κ·p̄) ) · |b| / B,

with r_b := max(r_j | j ∈ b). |b| is the number of jobs in b. p̄ is "the average processing time of the remaining jobs".

**The ready-time delay (r_b − t)⁺ is added to the slack.** A batch that must wait therefore gets more slack and a *smaller* index. Chiang et al. describe Mönch et al.'s best rule as "the rule which adds the machine idle time for waiting future jobs into the slack term in the BATC index".

### 2.3 Job index used to rank jobs within a family

There are two published forms:

- Mönch & Habenicht (2003), eq. (4), the "dynamic" index:
  I_ij,dyn(t) = (w_ij / p_j) · exp( −( d_ij − p_j − t + (r_ij − t)⁺ )⁺ / (k·p̄) ).
- Chiang et al. (2010), eq. (2); Sobeyko & Mönch (2011), eq. (2); Tan et al. (2014), eq. (16):
  I_j(t) = (w_j / p_j) · exp( −( d_j − p_j + (r_j − t) )⁺ / (κ·p̄) ).
  This is printed identically in all three.

The second form has no separate "− t" term. I cannot tell which form the 2005 original uses **[INFERRED: the 2003 form is internally consistent with the BATC-II index, so I recommend it]**. Both forms *add* the job's waiting time to the slack.

For comparison, Mönch & Habenicht (2003) also give:

- A static ATC, eq. (2): (w/p)·exp(−(d − p − t)⁺/(k·p̄)).
- An earlier batch index, eq. (5): (w̄_b / p)·exp(−(d_min,b − p − t + (r_b − t)⁺)⁺/(k·p̄))·min(n_b/B, 1).

They note that this rule "does not necessarily form full batches, however, it is sometimes more advantageous to leave a tool idle and wait for an important lot".

### 2.4 Parameter values [READ]

| Parameter | Value | Source |
|---|---|---|
| κ (look-ahead) | 0.5 to 5.0 in steps of 0.5 (10 values); keep the schedule with the smallest TWT | Chiang et al. 2010 ("ten different values of k from 0.5 to 5 in increments of 0.5", following [24] = Mönch et al. 2005); Sobeyko & Mönch 2011; Tan et al. 2014 |
| Δt, thres | Δt = 8, thres = 10, "identical to … Table 2 and Table 8 in [24]" | Chiang et al. 2010 |
| Δt, thresh | Δt = 4 and thresh = 15, "because we know from (Mönch et al. 2005) that these settings lead to small TWT values" | Tan et al. 2014 |
| Δt, thresh | Δt := p̄/4 (p̄ = mean processing time of the instance's jobs), thresh = 15 | Sobeyko & Mönch 2011 |
| Δt (rule of thumb) | "a certain portion of the average processing time of the waiting lots" | Mönch & Habenicht 2003 |

In the Mönch et al. instance scale, the mean family processing time is 0.2·2 + 0.2·4 + 0.3·10 + 0.2·16 + 0.1·20 = 9.4. So Δt = 4 to 8 corresponds to about 0.4 to 0.85 p̄ **[INFERRED arithmetic]**.

### 2.5 Mönch et al. (2005) instance design and benchmark [READ, as restated by Chiang et al. 2010, Table 2, generated "in the same way as in [24]"]

- Families f ∈ {3, 6, 12}; machines m ∈ {3, 4, 5}; jobs n ∈ {180, 240, 300}; B ∈ {4, 8}.
- Family processing times 2, 4, 10, 16, 20 with probabilities 0.2, 0.2, 0.3, 0.2, 0.1.
- w_j ~ U(0, 1); r_j ~ U(0, α·Σp_j/(mB)) with α ∈ {0.25, 0.5, 0.75}; d_j − r_j ~ U(0, β·Σp_j/(mB)) with β ∈ {0.25, 0.5, 0.75}.
- 486 categories × 10 instances = 4860 instances.

Chiang et al. also report Mönch et al.'s comparison:

- The variant BATC-II_GA-1_BATC-II forms batches with the TWD/BATC-II heuristic, assigns them to machines with a GA, and sequences them with BATC-II.
- It was second best (89.89%), against GA-2_DTH (91.82%), at about 1/70 of the time (58.37 s vs 4038.15 s).

## 3. Does `model/baselines.py` match? Exact changes needed

I read `model/baselines.py` (102 lines) and compared it with Section 2.

| Element | Literature [READ] | Our code | Verdict |
|---|---|---|---|
| Ready-time term in the slack | **+ (r − t)⁺**: waiting increases slack, so the index falls | `slack = job.due_date - p - t - max(r_b - t, 0)`: **minus**. Waiting reduces slack and *raises* the index. | **Wrong sign. Must change.** The docstring formula has the same sign error. |
| Job ranking within a family | ATC with the job's own r_j, same + sign (Section 2.3) | `_atc(j, p, t, j.release_date, …)`: job-ready ATC, but with the minus sign | Structure matches; sign wrong (same fix) |
| Candidate batches | Top-`thresh` jobs by ATC (10 or 15); **all** batches (subsets) of them are scored; the best over all families and subsets is chosen | One batch per family: greedy EMS packing of **all** window candidates in ATC order | **Differs.** This matters: the literature can pick a smaller batch of ready jobs over a fuller batch that must wait. Ours always includes window jobs that fit, so it often waits. |
| Fullness factor | \|b\|/B or min(\|b\|/B, 1) | Area utilisation Σ w·h / (W·H) | Acceptable documented adaptation (capacity is 2D, not a job count) |
| Extra factor exp(−(r_b − t)⁺/(κ2·p̄)) | Not in any source | Present; κ2 = inf disables it | Our extension. With the sign fixed and κ2 = inf, the index equals BATC-II (with area fullness). |
| κ grid | {0.5, 1.0, …, 5.0}, 10 values | (0.5, 1, 1.5, 2, 3, 4, 5), 7 values | Add 2.5, 3.5, 4.5 |
| Δt | Δt = 8 or 4 (about 0.4–0.85 p̄), or p̄/4 | (0, 0.5, 1, 2, 4) × p̄ (remaining-job p̄) | Fine as a grid; add 0.25 to cover Sobeyko & Mönch's p̄/4 |
| thresh | 10 (Chiang, from Mönch 2005) or 15 (Tan; Sobeyko) | None (all window candidates) | Add a `thresh` parameter |
| Decision epochs | Machine becomes available **or** a new job arrives within the window ("time t' ≤ t + Δt of the next event") | Only machine-free times; the chosen batch is committed immediately, even if it must wait for r_b | Minor difference. The sources do not say whether a waiting batch is re-evaluated at job arrivals [INFERRED]. Optional. |
| Start time | max(t, r_b) | max(free, r_b), then +1 until the start is unused (loading resource); optional delay to median due − p | Our documented adaptations |
| Selection over the grid | Smallest TWT | Lexicographic (#batches, ΣE+T) | Consistent adaptation to our objective |
| Weights, p̄ | w_j; p̄ = mean of remaining jobs | w = 1; p̄ = mean of remaining jobs | Matches |

**Exact changes to make in `model/baselines.py`.** I did not edit the file.

1. In `_atc`, flip the sign:
   - Now: `slack = job.due_date - p - t - max(r_b - t, 0)`.
   - Should be: `slack = job.due_date - p - t + max(r_b - t, 0)`.

   This one function serves both the within-family ranking (r = r_j; the Mönch & Habenicht 2003 eq. (4) form) and the batch index (r = r_b; BATC-II).
2. Replace "one greedy batch per family" with literature-style candidates:
   - Rank the family's window jobs by ATC and keep the first `thresh` of them.
   - Enumerate subsets of those jobs. Keep the ones our EMS packer can place in one W×H area.
   - Score each subset with the BATC-II index (area fullness).
   - Take the maximum over all families and subsets.

   Practical notes:
   - Packing feasibility is (close to) monotone, so skip supersets of an infeasible subset, and memoise packings.
   - If full enumeration is too slow inside the parameter grid, use thresh ≈ 8. As a fallback, score only the "prefix" batches: greedy packing of the top-1, top-2, …, top-thresh jobs. If we use the fallback, say so in the paper.
3. Set `KAPPA1 = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)`.
4. Add a `THRESH` grid. Suggested: (10, 15), or 8 if runtime forces it.
5. Add 0.25 to `LOOKAHEAD`, giving (0, 0.25, 0.5, 1, 2, 4).
6. Fix the docstring formula (+ sign). Remove or qualify the claim that κ2 = inf gives the standard BATC-II form: it holds only after changes 1 and 2.
7. For the paper, report two variants separately:
   - "BATC-II (literature form)": κ2 = inf, no delay, with the loading-resource and area adaptations.
   - "BATC-II + our extensions": κ2 grid and the E/T delay.

   This keeps the published rule distinguishable from our additions.
8. Optional: re-run the decision at job-arrival events within the window. The sources describe this, but do not say whether an already-selected waiting batch is revised.

## 4. Hu, Che, Ng, Deng (2024), C&OR 162, 106474

**Access.** Not read.

- OpenAlex and Semantic Scholar mark it closed, and ScienceDirect returned 403.
- arXiv, GitHub and OpenAlex searches found no preprint, thesis or code.
- NUS ScholarBank returned 403, so a thesis there could not be checked.
- Related open items by the first author exist only on SSRN, which is blocked by Cloudflare here:
  - SSRN 4673689: Hu, Zou, Ng, Lu (2023), unrelated parallel AM machines with irregular 2D packing.
  - SSRN 4714938: Wu, He, Hu, Li, Shi, "Learning to solve single-batch-processing machine scheduling problem with two-dimensional packing constraints", C&OR (2026) 107549.

**What is known (from earlier search summaries of the ScienceDirect abstract page; not re-read):**

- Unrelated parallel batch machines; 2D job sizes; release and due dates; total tardiness objective.
- A MILP.
- ALNS with 11 removal and 7 insertion operators.
- Skyline vs Open Space packing; 48 instance categories.

**Same-group predecessors [ABSTRACT, Semantic Scholar API]:**

- Che, Hu, Zhang, Lim (2021), C&OR 130, 105245:
  - Unrelated parallel batch machines in AM; part orientation selection; makespan; MILP.
  - **Simulated annealing** "with designed packing strategies based on the skyline representation", a Trie data structure for speed, and four post-optimisation methods.
- Hu, Che, Zhang (2022), C&OR 144, 105847:
  - Unrelated parallel AM machines, 2D packing, unequal release times, multiple orientations; makespan; MILP.
  - **ALNS with the skyline packing pattern**; "several destroy and repair operators designed based on the characteristics of the AM scheduling problem".
  - Three dataset types with different release-time ranges.

Search summaries earlier in the day had swapped the methods of these two papers; the API abstracts above are authoritative.

**Zeng & Zhang (2022)**, IEEE T-Rel 71(1) 139–148 [ABSTRACT, OpenAlex]:

- Single batch machine with 2D rectangular packing.
- Multiobjective MILP: total weighted waiting time and resource utilisation.
- ALNS with "three kinds of destroy operators and repair operators".
- Experiments on lockage (ship-lock) scheduling. It found optimal solutions in most cases with ≤ 30 items and beat GA, SA and two VND variants up to 50 items.
- Operator details are not in the abstract.

**Recommendation.** Unchanged. It is the closest competitor on problem structure, but it cannot be re-implemented faithfully. Ask the authors for the paper, code and instances. OpenAlex lists Ng (NUS) as a coauthor; the corresponding author is not known.

## 5. Gai & Zhou (2026), SSRN working paper 6736045

**Access.** Full abstract read via Crossref [ABSTRACT]. The SSRN abstract page and PDF are behind Cloudflare here.

**Abstract content:**

- Metal powder AM (laser powder bed fusion), batch mode. "Parts in the same batch share an identical completion time, inevitably leading to earliness or tardiness penalties."
- Non-identical parallel machines with 2D packing constraints; minimise total earliness and tardiness penalties.
- A MILP.
- A **combinatorial Benders decomposition "that separates assignment and batching decisions from packing feasibility checks"**.
- A **penalty-based earliness/tardiness heuristic (PET)** for large problems, which "scales efficiently to hundreds of parts with competitive performance".
- Benders beats direct MILP in quality and CPU time.

**Not available.** The PET steps, the Benders master and cuts, the machine type (uniform or unrelated), release dates, rotation, and instance generation.

**Recommendation.** Cite it as the closest work on objective. Do not re-implement it.

## 6. Zhang, Shan, Zeng (2023), IEEE T-Rel 72(3) 1265–1275

**Access.** Full abstract read via OpenAlex [ABSTRACT]. Closed; no open copy, thesis or code found.

**Abstract content:**

- Problem "PBS-2D"; a MILP minimising makespan.
- The problem is split into three subproblems: job-machine assignment, 2D job placement, and job sequence optimisation.
- OBRKGA handles assignment and sequencing. It "generates the initial population based on the idea of orthogonal experimental design, so that the whole solution space can be scanned evenly".
- "A bin packing algorithm based on best fit" handles placement.
- OBRKGA beat BRKGA, moth-flame, PSO, gravity search and the MILP on random instances.

**Not available.** The orthogonal array used, the chromosome and decoder, the machine-selection rule, rotation, and parameters.

The general orthogonal-design initialisation idea is Leung and Wang (2001) **[INFERRED link]**: quantise genes into levels, then use the rows of an orthogonal array as initial chromosomes.

**Recommendation.** Use it as our method's ancestor in the ablation. Check the details via IEEE library access before claiming we follow it.

## 7. Horn, Demirović, Yorke-Smith (2023), ICAPS 33, 171–179 [READ]

Read from `https://repository.tudelft.nl/file/File_90afec03-6996-41a4-88a4-31485dc2d915` (final published version, TU Delft green OA).

**Problem (Section 3):**

- n items with width, height, release time r_i and deadline d_i. "The time window [r_i, d_i] refers to the start time of processing", so it is a hard window on the batch start.
- Incompatible families. Items share a batch only if they have the same family, overlapping time windows, and a feasible 2D shelf strip packing:
  - items side by side on shelves of total width ≤ W;
  - shelf height = tallest item;
  - shelves stacked to total height ≤ H.
- Batch processing time p_a depends on the family. There are sequence-dependent family setup times δ_ab.
- m homogeneous parallel machines. The batch time window is the intersection of its items' windows.
- Rotation is not part of the problem description. The paper contrasts its shelf constraint with Li & Zhang (2018), where items "can be rotated and freely moved". **[INFERRED: fixed orientation.]**

**Objective.** Minimise makespan plus number of batches, as an unweighted **sum**: master problem objective (4a) is min θ + Σ_k z_k. It is not lexicographic, and there is no due-date or E/T term.

**Method:**

- Time-window decomposition: predefined candidate batches for every intersected window per family.
- Three-stage LBBD:
  - The MIP master assigns items to batches, with an area relaxation and r(k) + p_a(k) ≤ θ.
  - The packing subproblem is a network-flow MIP over a zero-suppressed BDD of shelf assignments, with feasibility cuts strengthened by item removal.
  - The scheduling subproblem is a **CP Optimizer model** with interval variables, `alternative` over machines, and `noOverlap` with setup times. It produces makespan cuts.
- Compared with a monolithic MIP (CPLEX 20.1) and a monolithic CP model (CP Optimizer 20.1), with a 1 h limit.

**Instances:**

- n ∈ {20, 40, …, 140}; families o ∈ {5, 10}; machines m ∈ {3, 5, 10}; 30 instances per class; 1260 in total.
- The text says m ∈ {5, 10}, but Table 1 and the total of 1260 imply {3, 5, 10}.
- The dataset is cited as DOI 10.4121/21641630; that DOI did not resolve when I tried it.

**Results.** LBBD solved 909 of 1260 instances to optimality, MIP 729 and CP 330. Instances with 3 machines and 10 families are the hardest: 0–10% optimal at n ≥ 80.

**Relevance to positioning.** It is the only paper found that combines families, time windows, 2D packing, parallel batch machines and a batch-count objective. It differs from ours in the following ways:

- Makespan plus #batches as a sum, versus our lexicographic #batches then E/T.
- Hard start windows, versus soft due dates.
- Shelf packing without rotation, versus free 2D packing with rotation.
- No common loading resource, but sequence-dependent setups.
- An exact method that tops out around 140 items.

The authors also cite Tang & Beck (2020): two-stage bin packing plus hybrid flow shop, minimising open bins and total tardiness with a three-phase LBBD. That is another bins-plus-tardiness reference for our related work **[not read]**.

## 8. Other 2023–2026 work (unchanged; abstracts or search summaries only)

| Paper | What it does | Note |
|---|---|---|
| Ma, Sun, Zhao (2026) Annals of OR 358(3) 1169–1198 (open PDF on ira.lib.polyu.edu.hk; not fetched this round) | Unrelated AM machines, release times, makespan; LBBD (master: assignment and batching; subproblems: sequencing) | Exact; makespan |
| Bennell, Lee, Potts (2013) IJPE 145(2) | GA for 2D bin packing with due dates; hierarchical number of bins and max lateness | Single machine; similar #bins-first logic |
| Arbib, Marinelli, Pizzuti (2021) EJOR 291(1) | 2D bin packing with due dates; number of bins and max lateness; sequential value correction heuristic | No machines or release dates |
| Polyakovskiy, Makarowsky, M'Hallah (2017), arXiv 1703.07290 | Single machine, 2D bin packing batches, weighted E/T | Single machine |
| Elidrissi et al. (2024) C&OR 167; Hasani & Werner arXiv 2608.12087 | Parallel machines with one common loading/unloading server, no batching | For stating our loading-resource constraint |

## 9. Inferred or unverified items

- Which job-ATC form (Section 2.3) the 2005 original uses: inferred, since the original was not read.
- Whether a selected but waiting batch is re-evaluated at job arrivals in the TWD procedure: not stated in the sources read.
- The Δt-to-p̄ conversion (Section 2.4): my arithmetic.
- Everything about Hu et al. (2024) beyond the metadata: from earlier search summaries, not re-read.
- The details of Gai & Zhou, Zhang et al. and Zeng & Zhang beyond their abstracts: unknown.
- No rotation in Horn et al.: inferred.
- All adaptations of BATC-II to our problem (area fullness, EMS packing, loading-resource start rule, κ2 factor, E/T delay, lexicographic grid selection): our design choices, not from the papers.

## 10. Downloaded files (scratchpad, not in the repository)

`/tmp/claude-0/s/064723895396/scratchpad/papers/`:

- `chiang2010.pdf` (Chiang, Cheng, Fu 2010 accepted manuscript)
- `wsc03_167.pdf` (Mönch & Habenicht 2003)
- `wsc11_180.pdf` (Sobeyko & Mönch 2011)
- `wsc14_222.pdf` (Tan, Mönch, Fowler 2014)
- `wsc12_inv217.pdf`, `wsc22_346.pdf` (related WSC papers, not used)
- `horn_tudelft.pdf` (Horn et al. 2023)

The PNG crops of the formula pages and text extractions are in the same folder.
