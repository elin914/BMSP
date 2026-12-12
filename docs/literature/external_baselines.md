# External baselines: what we can re-implement

Compiled 2026-12-12. Purpose: choose one or more published algorithms to re-implement as an external baseline for our problem, and record the method detail available for each.

## 0. Access status: read this first

**No full text was read in this session.** The reason is the session's network, not the publishers. This cloud session's network allowlist is empty (only package registries are reachable). WebFetch failed at DNS resolution (`getaddrinfo ENOTFOUND`) for `api.openalex.org` and `www.econbiz.de`. The harness then said not to try further sites until the hosts are allowed. So the "publishers refuse automated fetching" seen earlier was most likely this same network block.

Everything below comes from two sources:

- **(S)** WebSearch result summaries. The search tool reads the pages and returns short summaries or quotes. These are abstract-level at best, and I name the page each one came from.
- **(K)** My own knowledge of the standard literature. I mark it **(K, not verified this session)**. It must be checked against the paper before anything is published.

Many of the papers or close substitutes have **open copies that are blocked here only by the network**. To read them, these hosts need to be allowed in the environment's network settings:

| Host | What it would give us |
|---|---|
| `web.ntnu.edu.tw` | Chiang, Cheng, Fu (2010) C&OR, unedited manuscript PDF (`/~tcchiang/publications/Chiang%20et%20al.%20(COR10)-unedited.pdf`). It restates the BATC rules and is the best open source for verifying the formulas in Section 3. |
| `keep.lib.asu.edu`, `core.ac.uk` | Tewari (ASU thesis): ATC/BATC with time-window decomposition, incompatible families, unequal ready times. Same text at `core.ac.uk/download/pdf/79564307.pdf`. |
| `www.academia.edu` | A copy of Mönch, Balasubramanian, Fowler, Pfund (2005) (`/45240797/...`). It may need a login, so it may still be unusable. |
| `opus.bibliothek.uni-augsburg.de` | Recent open Augsburg C&OR/thesis PDFs on parallel batching with families. |
| `papers.ssrn.com` | Gai & Zhou (2026) working paper 6736045. Download may be blocked by bot protection even when allowed. |
| `ira.lib.polyu.edu.hk` | Open PDF of the 2026 Annals of OR LBBD paper on AM scheduling with unrelated parallel machines (Section 6). |
| `ojs.aaai.org`, `repository.tudelft.nl` | Horn, Demirović, Yorke-Smith (2023) ICAPS papers (open). |
| `iris.univpm.it`, `eprints.soton.ac.uk` | Arbib et al. (2021) preprint; possibly Bennell, Lee, Potts (2013). |
| `arxiv.org`, `export.arxiv.org` | Polyakovskiy et al. (2017) JIT 2D batch scheduling (arXiv 1703.07290); Elidrissi et al. (arXiv 2306.16669); BRKGA review (arXiv 2312.00961). |
| `api.openalex.org`, `api.unpaywall.org`, `api.semanticscholar.org` | Open-access PDF locations for any DOI. |

The search summaries did not surface an open version of Hu et al. (2024), Zhang, Shan, Zeng (2023) or Gai & Zhou (2026) beyond the SSRN page. For those three, institutional access (ScienceDirect, IEEE Xplore) or an email to the authors is the realistic route.

## 1. Summary table

The "#" column follows the priority order of the request. Sections 2–6 cover Hu et al., ATC/BATC, Zhang et al., Gai & Zhou, and newer work, in that order.

| # | Paper | Access status | Re-implementable from what we have? | Effort if implemented | Recommendation |
|---|---|---|---|---|---|
| 1 | Hu, Che, Ng, Deng (2024) C&OR 162, 106474 | Abstract only (S). Pages summarised: sciencedirect.com/science/article/abs/pii/S0305054823003386; bohrium.dp.tech and aminer.org records. | No. Operators, weights, acceptance and parameters are unknown. | 2–3 weeks once the full text is in hand. | Closest problem. Get the full text (library or authors) first. Do not ship an "ALNS of Hu et al." built from guesses. |
| 2 | Gai & Zhou (2026) SSRN 6736045 | Abstract only (S). Page summarised: papers.ssrn.com/sol3/papers.cfm?abstract_id=6736045. | No. Neither PET nor the Benders scheme is described in the abstract. | 3–6 weeks (Benders), about 1 week (PET), once read. | Not now. It is unreviewed, unread, and set on a different machine environment. |
| 3 | Mönch, Balasubramanian, Fowler, Pfund (2005) C&OR 32(11) 2731–2750; Mönch, Zimmermann, Otto (2006) EAAI 19(3); Balasubramanian et al. (2004) IJPR 42(8) 1621–1638 | Abstract/snippets only (S). Formulas from (K, not verified this session). | **Yes.** The ATC / BATC-II time-window rule is short and standard. | 2–4 days with our packer and evaluator. | **Recommended primary external baseline.** Verify formulas against an open copy before submission. |
| 4 | Zhang, Shan, Zeng (2023) IEEE T-Rel 72(3) 1265–1275, DOI 10.1109/TR.2022.3201333 | Abstract only (S). Pages summarised: ieeexplore.ieee.org/document/9894108; ResearchGate record 363628950; BRKGA review arXiv 2312.00961. | Partly. We already implement OBRKGA in this spirit. Their exact settings are unknown. | Already done; checking fidelity needs the full text. | Keep as our internal ancestor/ablation, not as an external baseline. Check details via IEEE access. |
| 5 | Newer or adjacent work (Section 6) | Abstracts only (S) | Mostly exact methods (LBBD/MILP) or single-machine settings | Varies | Nothing closer than Hu et al. found. None is a better baseline than #3. |

## 2. Hu, Che, Ng, Deng (2024), C&OR 162, 106474

**Access.** Abstract only, from search summaries of the ScienceDirect abstract page (`https://www.sciencedirect.com/science/article/abs/pii/S0305054823003386`) and the aminer/bohrium index records. The bohrium record wrongly attaches arXiv id 1703.07290, which is Polyakovskiy et al.'s paper. No open copy (arXiv, SSRN, NUS ScholarBank, thesis) was found by search.

**What the abstract-level sources say (S):**

- Unrelated parallel batch processing machines. Jobs have non-identical 2D sizes (width, height), unequal release dates and due dates. "Time requirements" means release and due dates.
- Machine capacity is a 2D rectangle. Jobs may not overlap or stack. Rotation is reported in our earlier matrix as allowed (snippet). I did not re-confirm it this session.
- Processing times are machine-specific (unrelated machines). The ScienceDirect page states the objective is **total tardiness**. The problem is noted as NP-hard.
- A MILP model is given for small instances.
- An ALNS heuristic with **eleven removal and seven insertion operators** is used for large instances.
- Two packing patterns are compared: **Skyline** and **Open Space**.
- Experiments cover **48 instance categories**. They compare the two packing patterns and test ALNS performance.
- Job families are not mentioned in any source seen, so they are probably absent (inferred).
- The paper builds on the same group's ALNS work:
  - Che, Hu, Zhang, Lim (2021) C&OR 130, 105245: unrelated AM machines, 2D packing, release times, orientation selection, ALNS, **skyline packing pattern** (S).
  - Hu, Che, Zhang (2022) C&OR 144, 105847: unrelated AM machines, 2D packing, unequal release times, "several destroy and repair operators designed on the characteristics of the AM scheduling problem", three dataset types with different release-time ranges (S).

**Not available (needed to re-implement):** the operator definitions, adaptive weight update (segment length, scores, reaction factor), acceptance criterion, stopping rule, parameter values, the exact Skyline and Open Space procedures, the initial solution, instance generator ranges, and the MILP.

**What we can say generically (K, not from this paper).** In the standard Ropke and Pisinger (2006) ALNS:

- Operator weights are updated per segment from scores σ1 > σ2 > σ3 (new global best, improving, accepted) with a reaction factor.
- Acceptance is usually simulated-annealing.
- Removal operators are typically random, worst-cost, related (Shaw), and route/machine/batch removal. Insertion operators are greedy and k-regret.

The Lim group's skyline packing is most likely Wei, Oon, Zhu, Lim (2011, EJOR 215(2)): place each rectangle on the lowest skyline segment, scored by fitness and wasted space. "Open Space" is probably a free-space (maximal-rectangle) representation similar to our EMS. **Both attributions are inferred.** An ALNS built from these generic parts would be our ALNS, not Hu et al.'s.

**Adaptation to our problem (if the full text is obtained):**

- Identical machines are a special case of unrelated machines, so no change is needed there.
- Add a family-compatibility check in every insertion operator.
- Batch processing time becomes the family time p_f instead of a machine- or job-dependent time.
- Replace total tardiness by the lexicographic objective. For example, scalarise as M·(#batches) + Σ(E+T) with a large M, or compare lexicographically in the acceptance test.
- Add earliness, which needs idle-time insertion or a timing step.
- Add the single loading resource: no two batch starts may coincide.

**Effort.** About 2–3 weeks with the full text: 18 operators, two packers (we can substitute our EMS packer and note it), and tuning. It cannot be done faithfully without the text.

**Recommendation.** It is the most relevant competitor on problem structure. Ask the authors for the paper, code and instances; the corresponding author is probably T.S.A. Ng at NUS (inferred). If we get them, it is the strongest second baseline. If not, cite it as the closest related work and do not claim to re-implement it.

## 3. Classic dispatching: ATC / BATC with a time window (recommended)

**Access.** Abstracts and snippets only (S). The search summaries confirm the following:

- Mönch et al. (2005) study identical parallel batch machines (diffusion/oxidation) with incompatible families, unequal ready times and total weighted tardiness (TWT).
- They propose two decomposition approaches:
  - (i) Form fixed batches, assign the batches to machines with a GA, then sequence each machine.
  - (ii) Assign jobs to machines with a GA, then form and sequence batches per machine with "variations of a time window heuristic based on a decision theory approach".
- A later paper cites them for the batching index **BATC-II**, used in a time-window scheme where "the batch with the largest index is chosen among the different families".
- Instances follow Akturk and Ozdemir, with 3, 4 and 5 machines.
- Mönch, Zimmermann, Otto (2006) choose the ATC look-ahead parameter with machine learning (neural networks and inductive decision trees).
- The batch index is discounted by batch "fullness" and reduced when the batch's jobs are not yet ready. This comes from a summary of the Tewari thesis, which applies the same rule.

The formulas below are **(K, not verified this session)**. They are the standard forms in this literature. Check them against Chiang et al. (2010, open manuscript on web.ntnu.edu.tw) or the Mönch et al. (2005) paper before reporting.

**Notation.** At decision time t, family f has common processing time p_f. B is the maximum batch size (number of jobs). w_j is the weight. p̄ is the mean processing time of the remaining jobs. κ is the look-ahead (scaling) parameter. Δt is the time window. x⁺ = max(x, 0).

**Job index (ATC with ready times):**

I_j(t) = (w_j / p_f) · exp( −( d_j − p_f − t + (r_j − t)⁺ )⁺ / (κ · p̄) )

**Batch index (BATC-II):**

I_bf(t) = (n_bf / B) · Σ_{j∈b} (w_j / p_f) · exp( −( d_j − p_f − t + (r_bf − t)⁺ )⁺ / (κ · p̄) ),

where r_bf = max_{j∈b} r_j is the batch ready time and n_bf is the number of jobs in batch b. The factor n_bf / B penalises under-filled batches. BATC-I (also K) uses each job's own r_j instead of r_bf.

**Time-window dispatching procedure:**

1. When a machine becomes free at time t, let J(t) be the unscheduled jobs with r_j ≤ t + Δt.
2. For each family f, sort J_f(t) by I_j(t), descending. Form the candidate batch from the first min(B, |J_f(t)|) jobs.
3. Compute I_bf(t) for each family's candidate. Pick the largest. Start it at max(t, r_bf) on the free machine.
4. Remove its jobs. Advance t to the next machine-free time and repeat.

**Parameters.** κ and Δt are tuned per instance by grid search and the best result is kept. The exact grid in Mönch et al. (2005) is not verified. A grid commonly used in this line of work is κ ∈ {0.5, 1.0, …, 5.0} (K).

As a fair baseline we would choose our own grid and say so. A suggestion is Δt ∈ {0, 0.25, 0.5, 1, 2} · p̄. The rule runs in milliseconds, so a full grid costs little. The (2006) paper's point is that the best κ varies with the instance. Grid search per instance is the strong version of the baseline.

**Instance generation in the 2005 paper.**

- 3, 4 and 5 machines; generated "similar to Akturk and Ozdemir" (S).
- The family processing times 2/4/10/16/20 with probabilities 0.2/0.2/0.3/0.2/0.1 are commonly used in Mönch's papers (K, not verified).
- Not needed for us, since the baseline runs on our instances.

**Adaptation to our problem.** These adaptations are our design choices, not from the papers.

| Original element | Our adaptation |
|---|---|
| Batch of the first B jobs by ATC order | Greedy packing in ATC order into the W×H area with our EMS best-fit packer and 90° rotation. Skip a job that does not fit and continue down the list (first-fit by priority). |
| Fullness n_bf / B | Area utilisation U_b = Σ_{j∈b} w_j·h_j / (W·H). |
| p_f per family | Same: family batch time. p̄ is the mean p_f over remaining jobs. |
| Weights w_j | 1 for all jobs, since our objective is unweighted. |
| TWT objective (ATC ignores earliness) | Two options. (a) Use the BATC groupings and machine assignment, then re-time them with our CP Optimizer stage. We would report both "BATC" and "BATC + our CP timing", which separates grouping quality from timing. (b) Use an E/T-aware rule such as Ow & Morton's (1989) early/tardy priority. That formula was not read here and must be checked before use. |
| No server | Start time S_b = earliest time ≥ max(t, r_b) that keeps all batch starts distinct. With a loading duration δ, that means \|S_b − S_b'\| ≥ δ. |
| No batch-count objective | Optional minimum-utilisation threshold u_min: dispatch an under-filled batch only if no job of that family arrives within Δt, or if waiting would make a job tardy. This is in the spirit of minimum-batch-size and next-arrival rules (Glassey & Weng 1991; Fowler et al.), which were not read here. Report #batches as produced. |

**Optional stronger variant.** Mönch et al.'s decomposition approach (i) keeps the BATC batches and assigns them to machines with a GA, then sequences them. This adds about one week. The plain time-window BATC is usually reported as the reference heuristic in this line of work, so it is enough as a baseline.

**Effort.** 2–4 days, reusing our packer, instance reader, evaluator and CP stage. Add 1 day for the κ/Δt grid and experiment scripts.

**Recommendation. Implement this as the primary external baseline.** It is published and well known in batch scheduling. It handles families, release dates, due dates and parallel batch machines natively. It needs only short formulas. Reviewers will recognise it. Its weakness on our objectives (no earliness, no explicit batch minimisation) is part of what our method addresses.

## 4. Zhang, Shan, Zeng (2023), IEEE T-Rel 72(3), 1265–1275

**Access.** Abstract only (S). Pages summarised: IEEE Xplore document 9894108, ResearchGate record 363628950, and the BRKGA review (Londe et al., arXiv 2312.00961; EJOR 321(1), 2025). DOI is 10.1109/TR.2022.3201333. It was online in 2022; 72(3) is the 2023 issue.

**What the sources say (S):**

- Parallel batch processing machines; 2D rectangular packing constraints; MILP minimising makespan.
- An improved BRKGA ("OBRKGA") for job-machine assignment and job sequencing.
- The initial population comes from orthogonal experimental design, "to spread the initial search across the solution space".
- A best-fit-based bin-packing heuristic places the jobs.
- Two benchmark sets are used (ResearchGate record).
- The BRKGA review says the orthogonal initialisation improved convergence and gave more robust and stable results than several alternatives.
- Rotation, the identical/unrelated machine type, chromosome length and decoder details, and parameter values (population size, elite and mutant fractions, ρ_e, stopping rule) are **not available**.

**General background (K, not from this paper).** Orthogonal-design initialisation follows Leung and Wang (2001):

- Quantise each gene's range [0, 1) into Q levels.
- Take an orthogonal array L_M(Q^K) with K columns, grouping genes into K factors when the chromosome is longer than K.
- Use its M rows as M initial chromosomes, then fill the rest of the population randomly if needed.

The same group's single-machine precursor is Zeng and Zhang (2022), IEEE T-Rel 71(1), 139–148: ALNS for single-machine batch processing with 2D rectangular bin packing. Its index terms include release times and total weighted tardiness (S). Li and Zhang (2018), IJPE 196, is the single-machine BRKGA origin.

**What we cannot check.** We cannot verify that our OBRKGA matches theirs in the orthogonal array used, the decoder (sequence then best-fit, machine selection rule) or the parameters.

**Recommendation.** Treat it as the methodological ancestor and as an internal ablation (RKGA vs BRKGA vs OBRKGA), not as an external baseline. Before submission, read it via IEEE institutional access. Then either state that we follow it, or list the differences.

## 5. Gai & Zhou (2026), SSRN working paper 6736045

**Access.** Abstract only (S), from a search summary of `https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6736045`. Posted around May 2026, judging by the search result's age.

**What the abstract says (S):**

- Non-identical parallel machines in metal powder additive manufacturing (AM), with 2D packing constraints.
- Objective: minimise total earliness and tardiness penalties. Parts in a batch share one completion time, "which inevitably leads to earliness or tardiness penalties".
- "An effective exact and heuristic solution framework". Keywords include Benders decomposition, so the exact part is Benders-based (probably logic-based or combinatorial; inferred).
- A **penalty-based earliness/tardiness heuristic (PET)** for large-scale problems.
- Whether "non-identical" means uniform or unrelated machines is unknown. Release dates, rotation and instance generation are unknown.

**Re-implementation.** Not possible from the abstract.

**Adaptation if read.**

- The Benders master would assign jobs to batches and machines with family and server constraints.
- The subproblems would check 2D packing feasibility (our EMS packer or a CP packing model) and do E/T timing.
- This matches our CP stage conceptually, but it is an exact method and will not scale to our larger instances.

**Effort.** PET is perhaps about 1 week once read. Benders is 3–6 weeks.

**Recommendation.** Do not use it as a baseline now: it is an unreviewed preprint, unread, and set in a different machine environment. Cite it as the closest work on objective, and re-check for a journal version before submission.

## 6. Other 2023–2026 work found (item 5)

No paper found combines 2D packing, parallel batch machines, families, a due-date objective (especially E/T) and a common loading server. The closest new or adjacent items:

| Paper | What it does (S) | Closer than Hu et al.? | Re-implementable? |
|---|---|---|---|
| Ma, Sun, Zhao (+ Chen per one listing), "Logic-based Benders decomposition for additive manufacturing scheduling on unrelated parallel machines", Annals of OR 358(3) 1169–1198 (2026). Open PDF: ira.lib.polyu.edu.hk/bitstream/10397/118448/1/s10479-026-07087-z.pdf (blocked here). | Unrelated AM machines, part release times, MILP with valid inequalities and symmetry breaking, makespan. LBBD master assigns parts to batches; subproblems sequence batches per machine. Cites Hu et al. (2022) ALNS. | No (makespan, no due dates, no families) | Probably yes, since the text is open. But it is an exact method for makespan, so not a fit for our objective. |
| Horn, Demirović, Yorke-Smith (2023), ICAPS 33, 171–179, "Parallel Batch Processing for the Coating Problem" (open at ojs.aaai.org/index.php/ICAPS/article/view/27192). | Parallel machines; 2D shelf strip packing on planetaries; start time windows; same family and overlapping windows needed to share a batch; minimise makespan and number of planetaries; two-phase LBBD vs MILP and CP. | Closest on objective structure (#batches) and families | Yes in principle (open text), but exact. Useful as a small-instance reference, not as a heuristic baseline. |
| Zeng & Zhang (2022), IEEE T-Rel 71(1) 139–148 | Single-machine batch with 2D rectangular bin packing; ALNS; release times and TWT (index terms). | No (single machine) | Paywalled; not read. |
| Bennell, Lee, Potts (2013), IJPE 145(2) 547–560 | GA for 2D bin packing with due dates. Bins have a fixed processing time. Hierarchical objective alternating between max lateness and number of bins. | No (single machine), but similar lexicographic #bins/lateness logic | Possibly via Southampton eprints (not verified). |
| Arbib, Marinelli, Pizzuti (2021), EJOR 291(1) 101–113 (preprint on iris.univpm.it) | 2D non-oriented bin packing with due dates; number of bins and max lateness; non-dominated solutions; sequential value correction heuristic; larger industrial instances. | No (no machines or release dates) | Probably (open preprint). Relevant to our #batches-first objective. |
| Polyakovskiy, Makarowsky, M'Hallah (2017) GECCO; arXiv 1703.07290 | Single machine; items with width, height, due date and E/T penalties; 2D bin packing batches; heuristics hybridised with GA, SA and hill-climbing (per a ResearchGate summary). | No (single machine) but E/T | Yes (arXiv), but single-machine. |
| Zipfel, Arık, Buscher (2026), Int J Adv Manuf Technol | Unrelated parallel AM machines with due dates; constructive heuristic plus Hopfield-network improvement vs GA. | No | Not read. |
| Finco et al. (2025) (via search summary) | Unrelated parallel AM batch scheduling; NSGA-II with four decoders; makespan and total tardiness. | No | Not read. |
| Elidrissi, Benmansour, Hasani, Werner (2024) C&OR 167, 106638 (arXiv 2306.16669); Hasani & Werner arXiv 2608.12087 | Parallel machines with one common loading/unloading server, no batching. | Only for the server constraint | The server models could inform how we state our constraint. Not a baseline. |
| Kweon, Kim, Kim, Kim (2026) C&OR 194, 107573 (TRID record) | Many-to-many pickup and delivery with time windows and 2D loading for shipbuilding blocks (Korea). | Same application domain, routing view | Not read. Not a batch-scheduling baseline. |

## 7. Recommendation

1. **Primary external baseline:** a time-window ATC/BATC-II dispatching heuristic (Mönch et al. 2005 line), adapted with area-based fullness, EMS packing with rotation, family batch times, and the distinct-start (loading resource) rule.
   - Report it alone and with our CP timing stage applied to its groupings.
   - Tune κ and Δt per instance by grid search.
   - Effort: 2–4 days.
   - Before submission, verify the two index formulas against an open copy (Chiang et al. 2010 manuscript or the Tewari thesis) once those hosts are allowed, or against the paper via library access.
2. **Second baseline, conditional:** Hu et al. (2024) ALNS, only after obtaining the full text, and ideally code or instances from the authors. Without the text, do not label any ALNS as theirs.
3. **Not as baselines:**
   - Gai & Zhou (2026): unread preprint and exact Benders.
   - Zhang, Shan, Zeng (2023): already our method's ancestor; use it in the ablation.
   - The exact LBBD papers (Horn et al. 2023; Ma et al. 2026): small-instance references at most.

## 8. Things marked as inferred or unverified

- All formulas in Section 3, the κ grid and the 2/4/10/16/20 processing-time distribution: (K), not verified this session.
- The Skyline attribution (Wei et al. 2011) and the meaning of "Open Space" in Hu et al.: inferred.
- "No families" in Hu et al. and in Zhang, Shan, Zeng: inferred from abstracts that do not mention families.
- The rotation flags for Hu et al. and Zhang, Shan, Zeng: not confirmed this session.
- Whether Gai & Zhou use logic-based or combinatorial Benders, and whether their machines are uniform or unrelated: unknown.
- All adaptations in Sections 2–3 (area fullness, u_min threshold, distinct-start rule, CP re-timing): our design choices, not taken from the papers.
