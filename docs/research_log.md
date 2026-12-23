# Research log

Chronological notes of the pilot (November 2026), translated from the original log.

**The numbers below are those of the pilot, except in the section "Formal experiments".** After the pilot, two issues in the duplicate detection of the beam
search were fixed (states that differed only in the current exclusive run were not merged, and among duplicates the
first one generated was kept instead of the cheapest), ties were made independent of the standard library, and every
experiment that runs on a workstation was rerun with the final code. Current values are in the notebooks (`notebooks/`; the text tables of `experiments/tables/` cited
below were replaced by them on 2026-11-27 and are in the git history).
The pilot results and code are in the git tag `pilot` (raw results in `experiments/*/*.txt` there).

## Reference paper

Stappert, Lutz, Brammer and Neumann, EJOR 332(1), 2026, pp. 52–65 (arXiv 2504.02644).

- **Method:** PPO with action masking. They prove that greedy retrieval is optimal (retrieve from the lane whose front
  has the current color) and add fast-track and greedy-storage masks. The policy is sampled for 5 minutes.
- **Baselines:** Gurobi with their ILP and with the ILP of Wu et al. 2021; greedy and fill-rate greedy (best Fu/Fl pair
  of a 101×101 grid per instance); greedy storage with RL retrieval; MSA (Epping and Hochstättler 2003, retrieval-only
  DP with greedy storage); SA (neighborhood = permutations within store or retrieve segments).
- **Metric:** ARPD against the best solution found by any method. **No lower bounds**; Gurobi does not prove
  optimality even on 2×2 after 10 h.
- **Signals of margin:** no method dominates. RL wins most groups at 5 min, but on 8×8 the fill-rate greedy (10
  colors) and the SA (15 colors) are better. With 10 h, the SA reaches 0–0.5 % on 8×8. On 2×2, Gurobi (10 h) beats RL
  by 5–12 %. There is no beam search or tree search among the baselines.

## Data

Instances from Mendeley Data (doi 10.17632/zbg64f6vb3.1, CC BY 4.0), in `instances/stappert2026/`: quadratic buffer
170, rectangular buffer 110, initially filled buffer 170, imbalanced color distributions 340.

## Implementation and first results (2026-11-21)

- Simulator with verification (the output must be a permutation of the input; the cost is recomputed), fill-rate
  greedy, beam search over "store in lane i" / "retrieve from lane i" with forced greedy retrieval, duplicate detection
  and lane symmetry. First guide (`lbtr`): cost + distinct remaining colors + 10⁻³ · transitions inside the lanes.
- Exact solver: 0-1 uniform-cost search. With and without forced greedy retrieval it finds the same optimum.

**2×2 (30 instances, `experiments/exact/exact_2x2.txt`):** the exact solver needs about 0.1 s per instance (Gurobi did
not finish in 10 h in the paper). The beam search is optimal on 30/30 with β = 1000 (< 1 s) and on 20/30 with
β = 100. Since the paper's RL is 5.3–11.9 % above Gurobi (10 h) on 2×2 and Gurobi cannot beat the optimum, the RL is
at least 5–12 % above the optimum.

## Calibration with the supplementary material (`experiments/tables/calibration.txt`)

- Their greedy heuristics (Appendix J, Algorithms 2 and 3) were reimplemented literally (`greedy-paper` solver).
- The mean of "their best solution at 5 min" implied by each greedy and its ARPD (Table F.1) **agrees between the two
  greedies** (±1–2 changes), so the instance reading and the cost count match theirs.
- **Absolute anchor (Table H.1, deterministic RL on 8×8):** the implied value gives 30.5 and 46.5 against the
  published 31.7 and 48.1, within ~4 %.
- On 2×2 the optimum is 42.1, 57.6 and 66.2 (5, 10, 15 colors). The paper's best at 5 min is ~46, ~66, ~74 and the
  RL with sampling ~47, ~69, ~77: **9–15 % above the optimum**. Gurobi with 10 h is ~6–7 % above the optimum.
- An earlier implied comparison that used our pilot fill-rate greedy (`greedy-fill`) was not reliable (that greedy is
  worse than theirs) and was replaced by this calibration.

## Flow continuity (secondary metric of the paper, Sec. 6.6)

The metric is the longest run of only stores or only retrievals. Without a cap, the beam search (β = 1000) almost
fills and empties the buffer (8×8 initially filled: mean 62.4 of 64), the behavior the paper criticizes in the SA and
Gurobi (`experiments/tables/flow_max_run.txt`). With a cap K on the run (`--run-cap`), the cost is unchanged (±1) for
K = 10 or 20 in every group; with K = 5 it rises only on 8×8 (17.4 → 20.4 and 25.5 → 29.8), still below the implied RL
(`experiments/tables/flow_run_cap.txt`).

## Novelty review (2026-11-21)

- **Exact DP: already exists in essence.** Epping (2004), PhD thesis, ch. 7 (flexible variant), uses the same state,
  duplicate detection, lane symmetry, forced greedy retrieval, Spieckermann's fragmentation bound and an MSA upper
  bound. Our contribution there is computational (certified optima of Stappert's instances).
- **Beam search: partially new.** There is no beam search for physical multi-lane buffers. Epping's rolling-horizon
  truncated DP (ch. 8) exists, and a beam search for virtual resequencing (Xu and Zhou 2016, not verified).
- Stappert et al. cite Epping and Hochstättler (2003) but only implement the retrieval-only MSA.

## Fragmentation guide (`fragtr`; `experiments/tables/main_results.txt`)

The guide uses the fragmentation bound of Spieckermann/Epping instead of the number of remaining colors.

| guide | β = 1k | β = 10k |
|---|---|---|
| lbtr | 602.2 | 575.4 |
| fragtr | **588.0** | **567.9** |
| best of the paper with 10 h (implied) | — | 672.8 |

(Sum of the means of the 17 groups of the main set.) The lbtr rows come from the first version of the beam search;
with the duplicate-detection key of the fragtr runs (which also includes the current exclusive run), lbtr with width
1k gives 608.2, so the advantage of fragtr is somewhat larger than in this table (see experiments/README.md). Against the best of the paper with 10 h, fragtr with β = 10k
(≤ 103 s) wins 15 of 17 groups; it loses on 15_7x7 (28.1 vs ~27.7) and 15_8x8 (23.6 vs ~22.6).

## Other sets (`experiments/tables/other_sets.txt`)

Same calibration (Tables F.3–F.5 and Table 6), 0 invalid solutions. Sum of group means against the best of the paper
at 5 min:

| set | best of the paper | RL | beam β = 10k | groups won |
|---|---|---|---|---|
| initially filled | 957.0 | 972.5 | **770.8** | 17/17 |
| imbalanced, exponential | 693.8 | 719.1 | **512.0** | 17/17 |
| imbalanced, linear | 687.6 | 720.6 | **527.5** | 17/17 |
| rectangular (10 colors) | 338.2 | 350.5 | **255.3** | 11/11 |

On the imbalanced sets with 15 colors the two greedies differ by up to ~4 changes, so the calibration is less precise
there. The paper reports no 10-h runs for these sets.

## Exact 3×3 optima (A*; `experiments/exact/astar_3x3_quadratic.txt`, `experiments/tables/optimality.txt`)

The 20 instances with 10 and 15 colors were solved with A* (fragmentation bound, beam search upper bound): 5–12 min
(10 colors) and 45–92 min (15 colors), with 1e8–1.3e9 states. The 5-color 3×3 optima come from the exact solver.

| group | mean optimum | fragtr 1k | fragtr 10k | lbtr 10k |
|---|---|---|---|---|
| 10 colors, 3×3 | 38.0 | 41.4 (+8.9 %) | 39.8 (+4.7 %) | 39.9 (+5.0 %) |
| 15 colors, 3×3 | 48.7 | 53.2 (+9.2 %) | 51.4 (+5.5 %) | 51.5 (+5.7 %) |

The beam search with width 10k (~20 s) reaches the optimum in none of these 20 instances. 4×4 optima are out of reach
of this A*: on 10-color 4×4 the bound stays at 11 against an upper bound of 28 after 1e7 states, and the limit is
memory, so splitting the search across machines does not help.

A* on the 3×3 instances of the other sets: 50 of 90 results are in `experiments/exact/astar_3x3_other_sets.txt`. The
other 40 runs finished, but their lines were lost because two machines appended to the same shared file; they have to
be rerun.

## Epping (2004, ch. 8) adapted, and ablation of the beam search (2026-11-22; `experiments/tables/ablation.txt`)

**Adaptation of Epping** (`epping` solver): rolling horizon, exact DP (0-1 BFS) over flexible operations until the
next w cars are stored, with at most M expanded states; the first half of the window is executed and the procedure
repeats. In a truncated window, the state with the most progress is chosen. End state: `--select cost` = minimum cost,
as Epping (ties: fragmentation bound, then transitions); `--select bound` = cost + bound (our reinforcement).
Deviations: Epping uses operation mode B3 (constant flow, 60 % occupancy) and plans and executes blocks of l/2 ∈
{3,5,7} cars (corrected 2026-12-02, see below; this entry said "2l"); here operations are flexible and w ∈ {4,6,8}
(w/2 executed), with M = 50,000 as in Epping. With M = 1e6 on 15_8x8_0 it gives 34 (w=8, 836 s) and 42
(w=12, 602 s), against 25 for the beam search with width 1k (11 s).

| method | sum | mean time |
|---|---|---|
| Epping, best single configuration (bound, w=6) | 679.2 | 20 s |
| Epping, best of 6 per instance (oracle) | 648.7 | 115 s (sum) |
| beam without guide, 1k / 10k | 817.8 / 771.8 | 2 / 29 s |
| beam lbtr, 1k / 10k | 602.2 / 575.4 | 4 / 41 s |
| beam fragtr, 1k / 10k | 588.0 / 567.9 | 4 / 42 s |
| paper: implied best at 10 h | 672.8 | 36,000 s |

- **The guide is the key ingredient.** Without it, the beam search is worse than Epping and than the paper on buffers
  ≥ 4×4 (10_8x8: 44.6 vs 15.4).
- The fragmentation bound improves on the remaining-colors bound by ~2 % with width 1k and ~1 % with 10k.
- **Epping 2004, adapted, already matches the best of the paper at 10 h**; the paper did not compare with it.

## Completeness of lane-assignment encodings (`experiments/tables/decoder_completeness.txt`)

Before writing an SA over lane assignments (a lane-assignment representation; the reference to "Chen et al. 2022/2023" given here could not be verified and was removed on 2026-12-02), a restricted A* measured the
best cost reachable with each decoder on the 30 instances of 2×2 (`astar --decoder A|B|C`):

| decoder | instances at the optimum | excess (+1 / +2 / +3) |
|---|---|---|
| A: retrieve the front of the chosen lane only if it is full | 7/30 | 15 / 5 / 3 |
| B: A + j fronts of the chosen lane retrieved before storing | 16/30 | 10 / 4 / 0 |
| C: A + j early retrievals, each from the lane with the longest front block | 12/30 | 14 / 3 / 1 |

No rule-based decoder is complete: the optimum requires choosing explicitly from which lane and when to retrieve. A
complete encoding needs either a DP that computes the retrieval schedule of an assignment (as in GA-RDP) or a sequence
of operations with repair.

## SA with a complete representation (2026-11-22; `experiments/tables/sa_60s.txt`)

`sa` solver: lane assignment + DP of the retrieval schedule. Tuned on 6 instances (`experiments/sa/sa_tuning_*.txt`):
T0 = 0.5, Tf = 0.01, decoder width 10 during the search and 5000 at the end, start from the greedy of Stappert
(Algorithm 2). With 60 s and seed 1 it sums 573.8 (beam 10k: 567.9). The SA is better with 15 colors on 3×3–7×7 (on
15_7x7 it gives 25.8, below the best of the paper at 10 h, ~27.7); the beam search is better with 5 colors, on 10
colors 7×7 and 8×8, and on 15_8x8. The per-instance minimum of both sums 557.7.

## Published per-instance results (figshare; `experiments/tables/literature_comparison.txt`)

Replication package of the action-masking paper by the same group (C&IE 2026), in `experiments/literature/lutz2025/`.
Its 170 instances are identical to the Mendeley ones.

- `ps_results_per_instance.csv` is in reward units: changes = 100 − value. None of their values is below our proven
  optima. The beam search with width 10k improves on their RL (all masks), their greedy and their Gurobi on **170 of
  170 instances**. Their RL is 13–39 % above the optimum on 2×2 and 3×3.
- Their code uses the same model as ours (retrieve the front, a change if the color differs, the first car counts,
  greedy retrieval forced by a mask).
- Their group means (`ps_results_*_colors.csv`) are 1–4 % above our implied RL in all 17 groups, which validates the
  ARPD calibration with an independent absolute reference.

## Hybrid: beam 1k + SA from its assignment (discarded; `experiments/tables/hybrid.txt`)

SA for 55 s (T0 = 0.1, decoder width 30) starting from the assignment of the beam search with width 1k: sum 564.7,
about 0.5 % better than the beam search with width 10k. Discarded: the gain is small and matching its time with the
other methods is awkward.

## Beam 10k vs SA with matched time and 5 seeds (2026-11-22; `experiments/tables/sa_time_matched.txt`)

On each instance the SA receives the (rounded) time of the beam search with width 10k; seeds 1–5. Wilcoxon
signed-rank test per group, beam vs the mean of the 5 seeds, with Holm correction over the 17 groups.

- Only 5_3x3 and 5_4x4 are significant (p_Holm = 0.033, in favor of the beam search). In the other 15 groups the two
  methods are indistinguishable; sums: beam 567.9, SA 577.6 (mean of seeds).
- With n = 10 per group the power is low: "no difference" does not prove equivalence.
- The spread between SA seeds is about 2 changes from 3×3 on; the beam search is deterministic.

## Large neighborhood search (2026-11-26; pull request #1)

A collaborator contributed an LNS (`lns` solver): start from the beam search with width 1k, and rebuild windows of
20–60 consecutive decisions with a beam search of width 100 that must reach the same buffer state at the end of the
window, tracking the identity of every car (a car that stays must be stored in its lane, no car behind it can leave,
and a car that stays is never retrieved), so the decisions after the window keep their cost. Non-worsening repairs are
accepted. In the pull request (pilot code, 60 s of wall-clock time on a 4-core machine, tuned on 6 instances of the
main set of the benchmark, seed 1), the sum of group means on the main set was 548.1 against 567.9 for the pilot beam
search with width 10k, with the largest gains on large buffers (−9 to −11 %).

Ported to the current code without those methodological issues: CPU time with the limit covering the initial beam
search, the start uses the beam search configuration selected on the validation set, duplicate states in the repair
keep the cheapest one (the pull request kept the first one), and ties at the cut of the repair are broken by a strict
total order (seeded hash of the state key, then the key). The unused lane permutation of the pull request was removed.
On 6 validation instances × 3 seeds (30 s), the port and the original give the same total (470). Its parameters are
calibrated on the validation set like the other methods (`lns.sh`).

## Formal experiments (2026-11-26/27; code `experiments-v2`)

**Protocol.** Every parameter is selected on a validation set of 790 instances generated like the benchmark and
disjoint from it (`instances/validation/`), with the rule "lowest total cost"; preliminary scans first set the range
and spacing of each grid, and a range is extended when its best value falls on the edge. CPU time, with every time
limit covering the whole run; 5 seeds; code frozen with a git tag and its hash logged by every job. Calibrations whose
results depend on time run PINNED (one process per core, all configurations under the same conditions); reported times
follow the timing protocol (one process per machine).

**Beam search calibration** (`beam_tuning.sh`, `experiments/tables/selection.txt`): bound (none, lb, frag) × weight w
of the transitions inside the lanes × tie-break (6 deterministic rules, random with 5 seeds as one rule), width 1k on
the 790 instances and 10k on the 170 of the main set; 316,800 runs. The first grid (w ∈ {0, 0.001, 0.1, 0.3, 1}) had
its best at 0.3 with distant neighbors, so it was refined (w ∈ {0.15, 0.2, 0.4, 0.5, 0.7}). Selected: **frag,
w = 0.4, random tie-break** (total 30,958.8; w = 0.3 +0.8 %, w = 0.5 +0.6 %, w = 0.001 +5.8 %). w = 0.4 is the best
weight of every bound at both widths. With w below ~0.01 the weight only breaks ties (costs and bounds are integers);
w = 0.4 trades color changes now for more homogeneous lanes. The time per node of the configurations of the grid
differs by less than ~10 % (width 10k: 37.5–43.8 s per instance under load), an order of magnitude less than what
would change the selection (tripling the width gains ~1 %).

**SA:** not calibrated. Its best preliminary configuration (60 s) totals 5,662 on the main validation set against
5,398.6 for the selected beam search with width 10k (~40 s), and its parameters move the cost by less than 1 %.
Before the weight was calibrated, the SA and the beam search with width 10k were tied (5,662 vs 5,649). Discarded.

**LNS** (`lns.sh`): preliminary scan of 12 configurations (60 s, seed 1, main validation set): none beats the beam
search with width 10k (5,393 with seed 1); the best (start width 3k) gives 5,416 (+0.4 %). Its repair guide weighs the
transitions inside the lanes, which compensated for the uncalibrated weight of the pilot beam search. Final
experiment: the LNS starting from the beam search with width 10k and the CPU time of the beam search with width 30k on
the same instance and seed (mean 125 s), seeds 1–5: beam 30k 5,339.6, LNS 5,353.2 (+0.25 %; the beam search wins
with every seed; the LNS wins on 4 of 17 groups, all large buffers). Discarded; report to the team in Claude Docs.

**Benchmark** (`run_all.sh costs|timed|final`, 27,490 runs, 0 invalid; tables in `experiments/tables/`):

| | main set | initially filled | imbalanced exp. | imbalanced lin. | rectangular |
|---|---|---|---|---|---|
| best of the paper, 5 min | 711.2 | 957.0 | 693.8 | 687.6 | 338.2 |
| beam 1k (2.4 s) | 556.3 | | | | |
| beam 10k (31.7 s) | **537.5** | **708.8** | **491.7** | **503.1** | **221.2** |

Sums of group means, mean over 5 seeds (range over seeds at 10k on the main set: 536.7–538.1); times of the main set
with the timing protocol. Against the best of the paper with 10 h (672.8): −20.1 %. The beam search wins on every group
of every set and on all 170 instances of the main set against RL, greedy and Gurobi.

- Ablation (main set, width 10k, vs selected): no bound +1.8 %, remaining-colors bound +0.5 %, w = 0 +18.2 %,
  w = 0.001 (pilot) +4.4 %. Epping's DP (bound, window 6): 683.9 in 21.8 s; best of its 6 configurations per instance
  650.0 in 126 s.
- Tie-break on the benchmark: random beats the best deterministic rule (width 1k, four sets: 25,529 vs 26,074).
- Optimality: 2×2 optimal in every run; 3×3 of the main set (pilot optima) gap 2.5 % (10 colors) and 3.3 % (15
  colors) with width 10k, optimal in 19 of 100 runs (w = 0.001: 3.8 % and 4.8 %, none).
- Decoder completeness (2×2): A 7/30, B 16/30, C 12/30 optimal.
- A quick check (`experiments/quick_check/`, not reported) gave the same effect of w on the benchmark as on validation.

**Quality/time curve** (`beam.sh curve`, main set, widths 100–30k, 5 seeds, PINNED: times ~8 % above the protocol;
`experiments/figures/quality_time.png`): w = 0.4 dominates w = 0.001 at every time. Width 300 with w = 0.4 (571.5,
0.7 s) matches width 3k with w = 0.001 (571.6, 9.7 s); width 3k with w = 0.4 (546.3, 10.5 s) beats width 30k with
w = 0.001 (554.5, 112 s). Width 100 (590.7, ~0.2 s) already beats the best of the paper with 10 h (672.8) and Epping
(683.9, 21.8 s), on every instance (vs Epping: 169 better, 1 tie).

**Run cap (flow experiment).** The pilot guided the search with a penalty on f − K − m (f = cars in the buffer,
m = cars still to come) and only checked feasibility once the input was exhausted. On the validation set (width 1k,
seed 1) a low penalty made the beam search end with no complete state (K = 5: 86 of 340 runs with penalty 0) and a
high one degraded the cost, with a best value that depended on K. The exact condition: the f + m retrievals still
needed are split by the m remaining stores into m + 1 runs of at most K, the first one of at most K − r when the
current run is a retrieval run of length r, so a state can be completed iff f ≤ K − r + m (K − 1). Pruning with it at
every state (`experiments-v3`) removes the penalty: no failures for any K, and costs equal or lower than the best
penalty of each cap (K = 20: 13,103 = 13,103; K = 10: 13,170 vs 13,251; K = 5: 13,701 vs 13,928). Runs without a cap
are unchanged (340/340 identical; regression test passes).

**Scope (2026-11-27).** Every experiment runs on the four sets of the benchmark (the main-set-only scope of several
experiments was inherited from the pilot); the Epping configuration is selected on the four validation sets. Dropped
from the experiments: the completeness of lane-assignment decoders (it supported the representation of the discarded
SA) and the pilot fill-rate greedy (`greedy-fill`; the literal reimplementation of the paper's greedies is the one
used). The implied values of the paper are no longer rounded to 0.1 (best at 10 h: 672.7 instead of 672.8). Reported
widths stay 1k and 10k (a fast and a quality setting, both well under the 5 min of the paper).

**Four sets (2026-11-27; `notebooks/benchmark.ipynb`, `notebooks/validation.ipynb`).** Epping's DP selected on the
four validation sets: (bound, 6) again (bound 8: +1.6 %; every other configuration +3.5 % or more); with M = 50000,
59-84 % of the runs truncate some window. Ablation at 10k (difference with frag, w = 0.4; main / filled / imbalanced /
rectangular): none +1.8 / +1.0 / +1.9 / +2.6 %; lb +0.5 / −0.2 / +0.4 / +1.9 %; w = 0 +18.2 / +15.2 / +16.8 / +48.9 %;
w = 0.001 +4.4 / +7.8 / +3.5 / +13.0 % (same pattern at 1k). Tie-break: the random rule is the best on every set and
width (best deterministic rule +1.5 % in total at 10k, +2.1 % at 1k); `progress` and `cost-low` give identical results
on every instance (25,280 pairs): every state of a level has u + cost = level (a store costs nothing, a chosen
retrieval always costs one change), so both orders coincide. `cost-low` was removed; the notebooks leave its runs out. Run cap at 10k: K = 20 +1.0 to +2.7 %, K = 10 +1.2 to +3.4 %, K = 5 +4.0 to +15.5 % (rectangular is
the most sensitive); no capped run exceeds its cap; without a cap the longest run reaches 51-56. Quality/time curve
(seed 1, PINNED): to match w = 0.001 at width 10k, w = 0.4 needs about 12x less time on the main set, 45x on filled,
54x on rectangular and 3.4x on imbalanced. The analysis scripts and text tables were replaced by the two notebooks.

## Pending (updated 2026-11-27)

- A* 3×3 rerun (every 3×3 instance of the four sets, 120 runs, including the 5-color ones of the main set), launched
  2026-11-28 21:14 with the timing protocol, code experiments-v4: two shards (`SHARD=k/2`, one process per machine,
  180 GB per job, MEMORY_KB=160000000, TIMEOUT=8h). The pilot results (`exact/astar_3x3.csv`) are kept as
  `astar_3x3_pilot.csv` and replaced by the new runs.
- Timed runs on the other sets (beam, small widths, exact 2×2, Epping): done 2026-11-28 20:30 (`notebooks/benchmark.ipynb`).
- Budget of Epping's DP (M), revised 2026-11-28. A local probe (hardest validation instance, bound, window 8) gave
  cost 42 -> 33 (-21 %) from M = 50k to 1M, with 20x the time and 4.5 GB. M is not calibrated (the lowest-cost rule
  would always pick the largest M); the planned 2 % rule with M = 1M is replaced by a quality/time curve of Epping
  (bound, 6) next to that of the beam search. Fit of time vs M on the 170 validation instances of the main set, under
  the conditions of the curve (PINNED=20; `experiments/epping/validation_budget_fit.csv`), sum of group means:
  M 500: 798.7 (0.24 s), 1.5k: 748.2 (0.71 s), 5k: 710.1 (2.5 s), 15k: 693.5 (7.8 s), 50k: 682.4 (25 s),
  150k: 678.1 (72 s), 300k: 674.5 (138 s); the beam search on the same instances: 559.2 (width 1k, ~3 s), 539.9
  (10k, ~38 s). From 50k to 300k only -1.2 % (the probe was an extreme case), below the 2 % rule: the tables keep
  M = 50k. The values matching the widths 100 ... 30k in time (log-log interpolation, rounded): 250, 1.5k, 6k, 20k,
  75k, 250k; `epping.sh curve` runs them on the four sets of the benchmark (~2-3 h on one node), after batch 2.
- Grid with width 10k on the other three validation sets (`beam_tuning.sh tune-10k-other`), last, low priority.
- Optional: report the number of generated states per run (a machine-independent measure of effort).
- Before publishing the code: remove or mark as pilot the legacy guides (`lbtr`, `fragtr`), the SA, the LNS, the
  hybrid, `greedy-fill` and the `--decoder` option of `astar`.

### 2026-11-28 23:25 — Epping quality/time curve done

`epping.sh curve` (PINNED 20, computo-05, experiments-v4): 4740 runs, no failures, 2 h 52 min. Mean times match the
beam search widths they were fitted to (main set: 0.12/0.70/3.0/10.1/37.7/114 s vs 0.18/0.69/3.0/10.6/38.5/121 s).
Main-set cost 836/740/707/691/678/674 for M = 250…250k: the curve flattens (−0.6 % from 75k to 250k), and Epping at
250k (674) is still far above beam search at width 100 (592). Same picture on the other three sets. Added to the
quality/time figure and tables in notebooks/benchmark.ipynb.

### 2026-11-28 23:35 — Epping curve: M = 400 instead of 250

M = 250 took 0.12 s on the main set vs 0.18 s for width 100, so M = 400 was run on the same node (computo-05), binary
(experiments-v4) and settings, to a new file (epping/quality_time_all_sets_m400.csv), with M = 250 repeated as a
control: identical costs, times ~6 % higher than in the curve run (0.132 vs 0.124 s). M = 400: 0.19 s on the main set
(0.20–0.23 s on the others), main-set cost 810 (vs 836 with 250, 592 for beam search at width 100). The figure uses
M = 400; epping.sh curve now lists 400.

### 2026-11-28 23:47 — 10k grid on the other three validation sets launched

`beam_tuning.sh tune-10k-other` (186,000 runs, ~2,400 CPU-hours estimated from the main-set 10k grid), experiments-v4,
JOBS=20, split in 8 shards (SHARD=k/8, ~15 h each) because the QOS limits jobs to 24 h. Shard 1 on computo-03 (job
23865); the rest as nodes free up, at most 3 jobs at once.

### 2026-11-29 16:36 — A* 3×3 done

`exact.sh --all` (TIMING=1, 2 shards on computo-01/02, experiments-v4): 120 of 120 instances proven optimal, no
failures; 17.5 h per shard, 32.8 CPU-hours in total, longest instance 1.5 h. The beam search upper bound was already the
optimum on 91 of 120. Same optima as the pilot on its 70 instances, ~13 % faster. benchmark.ipynb re-executed: the
optimality section now covers every 3×3 group. Gap of BS 10k on 3×3: 0.0–0.5 % with 5 colors, 1.7–2.5 % with 10, 1.9–3.3 %
with 15.

Grid 10k on the other sets: shard 1/8 done (11:54, 23,250 runs, 37 s per run); shards 2–8 paused by decision of the
user. Partial check (one seed of random per configuration, two disjoint groups of configurations): frag, w = 0.4,
random:4 is the best of its group on each of the three sets; the 10k ranking follows the 1k one.

### 2026-11-30 15:00 — 10k grid on the other sets: shards 2 and 3 done

Shards 2/8 and 3/8 (computo-01/02, 02:27–14:57, ~12.3 h each, no failures). Partial check with shards 1–3 (69,750 runs,
3/8 of the grid; random collapsed to the mean of the 2–3 seeds present): frag, w = 0.4, random is first of 82–83
configurations in both groups of instances (310 each); second is lb, w = 0.4, random (+0.37 % and +0.53 %). Shards 4–8
paused.

### 2026-11-30 16:40 — A* on 2x2: one exact method for both sizes

`exact.sh --all-2x2` (new mode, tag experiments-v5; TIMING=1, computo-09): A* with the fragmentation bound on the 120
2x2 instances, 14 s in total (mean 0.04 s per instance vs 0.11 s for the 0-1 search). 120 of 120 proven optimal, the
same optimum as the exact 0-1 search on every instance; the beam search upper bound was already optimal on all of them.
The reported optima (notebooks/utils.py `optima()`) now come only from the A* (2x2 and 3x3); the 0-1 search is kept
as a cross-check in benchmark.ipynb.

### 2026-12-02 — Epping's thesis checked (ch. 8)

Read against the thesis (Epping 2004, ch. 8, Alg. 8.1, sec. 8.2). Operation B3 (one store and one retrieval per step,
60 % occupancy); the DP plans the next l/2 ∈ {3,5,7} cars of a lookahead of length l and executes the whole block (the
earlier notes said "2l"; corrected in `epping.hpp` and above). Best state: minimum cost, ties arbitrary. 50,000 states
and 30 s per operation; with B3 every state of a layer has the same progress, so a premature end keeps the best state
of the last complete layer, the same as our truncation rule (most progress, then the criterion of `--select`). Epping
reports that larger buffers (up to 10x10) get worse "due to a premature end of Algorithm 8.1": truncation is part of
his method. Forced greedy retrievals are left out of ch. 8 only because B3 requires synchronized layers. Our window
(plan w, execute w/2) executes blocks of the same size as his but also sees the second half of the lookahead: a
reinforcement, like the bound rule and the tie-break by the bound.

### 2026-12-02 — Literature search

Systematic search of related work (summary and classification in `docs/references.md`). Only Epping (2004) and
Stappert et al. address the flexible variant with color changes as the objective; the store-then-retrieve and
retrieval-only methods are represented through the baselines of Stappert et al.; Bysko et al. (2020, 2024) are online
rule-based controllers with external timing and a different objective (read in full; not adapted). The reference to
"Chen et al. (2022, 2023), GA-RDP" could not be found and was removed. Works citing Stappert et al. (Google Scholar,
checked 2026-12-03): three, none on the same problem (an RL survey; GAT-GRU flow prediction in automotive general
assembly lines; BO-PPO for the tractive layout of railway turnouts).

### 2026-12-03 — Lane symmetry (E0: how many beam slots hold lane permutations)

Epping (2004, Sec. 7.2.2) keeps the lanes of a state in lexicographic order (full symmetry); our port of his DP and the
beam search only generated one successor per class of identical lanes (local symmetry); the A* already used full
symmetry. Option `--symmetry local|full` added (experiments-v6; Epping now defaults to full; the beam search keeps
local until the ablation decides; regression test passes on the server). E0 (`symmetry.sh diag`, job 24074,
computo-09): selected beam search, local symmetry, seed 1, on the 198-instance validation subset (`subset25.txt`);
costs identical to the stored runs (198/198 at 1k). Fraction p of the kept states that are a permutation of another
kept state (mean over instances): **0.44 at width 1k, 0.58 at 10k**; by set at 10k 0.50-0.63; by lanes at 10k: 2: 0.49,
3: 0.74, 4: 0.69, 5-8: 0.50-0.53. Full symmetry would therefore roughly double the effective width (x2 to x3.8 at
10k). Since tripling the width (10k to 30k) gives 0.9-2.0 %, the gain at equal time could be near or above the 0.5 %
threshold, depending on the overhead of the canonical key. Next: E2 (`symmetry.sh curve`).

### 2026-12-03 — Lane symmetry: decision rule changed (full is the standard)

The 0.5 % threshold of `symmetry.sh` treated full symmetry as an addition that had to justify itself. It is the
reverse: full symmetry is the standard (Epping 2004, Sec. 7.2.2; our A*), and local symmetry was an unintended
deviation. New rule: LCBS uses full symmetry unless E2 shows it is clearly worse at equal time (by 0.5 % or more at the
mean time of local symmetry with width 10k). E2 keeps running and becomes the ablation datum (local vs full). Partial
E2 results were known when the rule changed (about -1 % at equal width, 1.1-1.3x the time). If full is adopted, every
experiment is repeated from scratch (calibration included), with the final implementation (one canonical key).

### 2026-12-03 — Calibration with full lane symmetry: preliminary scan

`beam_tuning.sh prelim-full` (experiments-v7, job 24078, computo-01; code in a separate copy while v6 jobs ran):
same pattern as with local symmetry. Every w from 1e-4 to 1e-2 gives the same totals (lexicographic use); the useful
range is again 0.1-1 (frag: 5780 at 0.1, 5982 at 1; lb and none: w = 1 now about equal to 0.1). Full vs local at the
same configuration: frag -1.1 % (lexicographic w), -3.0 % at w = 1; none and lb at w = 0 unchanged. The grid of
`tune-full` (w in {0, 0.001, 0.1, ..., 1}) covers this range; the edge rule applies if the best w is 1.

### 2026-12-03 — Epping with full lane symmetry on validation (E1a)

`epping.sh validation-full` (experiments-v6, job 24075; the canonical key of v7 is identical, 60/60 rows reproduced):
the selected configuration is again (bound, 6) (31,483; then bound 8 +1.6 %, every other +3.9 % or more). Full vs
local at the same configuration: -0.24 % for (bound, 6) and between -0.52 % and +0.16 % for the others; runs with a
truncated window: 76 % -> 68 % for (bound, 6). Fixing the symmetry of the port changes Epping very little: its
limitation is the rolling horizon, not the budget. Benchmark with full symmetry, (bound, 6) only, timed:
`epping.sh benchmark-full` (experiments-v8, job 24080).

### 2026-12-04 — LCBS: full vs local lane symmetry (E2)

`symmetry.sh curve` (experiments-v6, job 24076; 198 validation instances of subset25.txt, widths 100-30k, seeds
1-5, PINNED 20). Full is better at every width and on every set: -1.2 to -1.5 % in total at equal width, with a time
ratio that falls from 1.54 (width 100) to 1.17 (30k). At equal time (full interpolated at the mean time of local):
-0.90 % at that of local 1k and -1.06 % at that of local 10k; by set -0.41 to -1.99 % (1k) and -0.75 to -2.38 % (10k),
rectangular the largest. Full stays (the rule: unless clearly worse at equal time). Local symmetry was our own
deviation and is not reported in the paper (no ablation); this file is kept as an internal record.

### 2026-12-04 — Epping: successors in canonical lane order

Epping with full symmetry was still not invariant to the numbering of the lanes: several equal-cost paths reach the
same end state of a window, the DP keeps the first one generated (lanes in index order), and only the first half of
the path is executed, so the next window starts from different buffers (seen even without truncation, e.g. 46 vs 45
and 42 vs 38 on renumbered copies). The thesis leaves these ties arbitrary. With --symmetry full the successors are
now generated in the canonical lane order (that of the canonical key), so the whole search is invariant to lane
renumbering, as LCBS is; neither is invariant to renumbering the colors. Identical lanes are now collapsed by
(capacity, content) instead of content only (no effect on the benchmark: all its lanes have equal capacity).
tests/invariance.py checks this on renumbered copies of instances of the four sets (and copies with unequal
capacities). The Epping chain with full symmetry is redone with this version (selection on validation, benchmark,
then M fit and curve); the v8 benchmark (job 24080) is superseded.

### 2026-12-04 — Epping v9 (canonical lane order) on validation

`epping.sh validation-full` (experiments-v9, job 24085): the selected configuration is again (bound, 6) (31,529; then
bound 8 +1.2 %, every other +4.0 % or more); best per set as before (bound 8 on the initially filled set, +1.5 %).
Against the v6-v8 run (index order): between -0.26 % and +0.41 % per configuration, +0.15 % for (bound, 6); per
instance 198 better / 385 equal / 207 worse (noise without direction, as expected from a change of tie-breaking).
Truncated runs 68 %. The timed benchmark (job 24087), launched before this result on the assumption that the
selection would not change, stands.

### 2026-12-04 — LCBS calibration with full lane symmetry (width 1k)

`beam_tuning.sh tune-full` (experiments-v7, job 24079; 237,000 runs, 790 validation instances; 235.5 CPU hours,
11.9 h on one node with 20 processes; preliminary scan 2.9 CPU hours). Selection by the rule (lowest total):
**frag, w = 0.4, tie-break fill** (25,190). Random (mean of 5 seeds) is +0.06 % (25,205; seeds 25,198-25,215, so fill
is below every seed); then lb w = 0.4 fill +0.54 %, frag progress +0.61 %. w = 0.4 is the best w of every bound and of
every set (frag, random), inside the range (0.3: +1.2 %, 0.5: +0.8 %): no extension. Best per bound (ablation of the
guide): frag 0.4 fill, lb 0.4 fill (+0.54 %), none 0.4 fill (+2.29 %).
With local symmetry the deterministic rules were 2.0-2.6 % behind random at 1k (fill +2.02 %); with full symmetry they
gain much more than random (fill -3.4 %, random -1.4 %). Likely reason (not verified): with local symmetry the permutations of a state tie exactly
and a deterministic rule keeps or drops them together, while the random hash of the (non-canonical) key splits them.
The selected method is deterministic: one run per instance, no seeds.

### 2026-12-04 — Epping v9 benchmark ((bound, 6), timed)

`epping.sh benchmark-full` (experiments-v9, job 24087): total 31,533, -0.27 % vs the reported run with local
symmetry (31,618) and -0.12 % vs v8 (31,570); by set -1.01 % to +1.16 % vs local. Time 5.89 h (local 4.92 h, +20 %).
Epping's numbers in the paper change by a few tenths of a percent.

### 2026-12-04 — experiments-v11: early stop and faster implementation (same results)

Changes that keep every result identical (cost, solution; for Epping also windows, truncations and expanded states),
checked against experiments-v10 on 48 instances x 5 beam configurations and 32 instances x 3 Epping configurations
(0 differences), regression 83/83, invariance test OK:
- Beam search: stops at the first level with a complete state (every state of a level has u + cost = level, so later
  complete states cost more; suggested in the paper session); duplicates skip the evaluation (same key, same level,
  so same cost and score: the replacement branch was dead); fill cached per candidate; tie-break rule precomputed;
  hash table reserved. Identical lanes in retrievals now collapsed by (capacity, content), as in stores (no effect on
  the benchmark: all its lanes have equal capacity).
- State: lanes stored inline (struct Lane, up to 31 cars, colors 1..255) instead of std::deque<int>: copying a state
  no longer allocates per lane (a third of the beam search time went to deque copies and frees).
- Epping: nodes hold the State instead of strings converted back and forth, and a node superseded by a cheaper path
  is marked dead instead of recomputing its key when popped. Same algorithm (same search order, dominance, budget,
  selection); only the data structures changed, as for the beam search, so that both are implemented with the same
  care.
Speed-up vs v10: beam search 3.2-5.5x (width 30k: 247 -> 66 s), Epping 2.3-3.5x (peak memory with M = 300k: 1.15 ->
1.77 GB). Every timed result is repeated with v11 (files *_v11.csv); the v10 timed runs (main, small, other, curve,
Epping budget fit) are superseded. The tie-break sensitivity (costs only) ran with v10 and stands, since the costs are
identical.

### 2026-12-04 17:45 — v11: LCBS curve and Epping budget fit done

`beam.sh curve` (9,480 runs) and `epping.sh budget-fit-full` (1,190 runs), v11, PINNED=20, all valid. Main set,
mean time per run: LCBS (w = 0.4) width 100: 0.13 s, 300: 0.38, 1k: 1.34, 3k: 4.5, 10k: 16.1, 30k: 50.1; Epping
(bound, 6) on the 170 validation main instances, M 500: 0.11 s, 1.5k: 0.33, 5k: 1.23, 15k: 4.1, 50k: 14.1, 150k: 41.4,
300k: 79.8. Log-log interpolation gives M = 583, 1,668, 5,387, 16,313, 57,392, 183,527; rounded to two significant
digits for `epping.sh curve-full`: 580, 1700, 5400, 16000, 57000, 180000.

### 2026-12-04 18:35 — v11: beam main, small widths and other sets done

`beam.sh main`, `small`, `other` (v11, TIMING=1, pinned, computo-01): all valid, costs identical to the v10 runs
(*_full.csv) on every pair (340, 3,950, 1,240); time ratio v10/v11 2.66 (main), 1.76 (small widths), 2.64 (other).
Main set: width 1k 5,535 (1.14 s), 10k 5,321 (13.1 s); other sets: 19,657 (1.21 s), 18,998 (14.1 s).

### 2026-12-04 19:25 — v11: Epping benchmark, ablation and flow done

- `epping.sh benchmark-full` (v11, timed, computo-09): 790 runs, all valid; cost and expanded states identical to the
  v9 run (epping_full_canon_benchmark.csv) on all 790 instances; total 31,533, 12.1 s per run (v9/v11 time 2.21).
- `beam.sh ablation` (v11, 7,900 runs, all valid), four sets, total cost at width 1k / 10k, vs the full method
  (frag, w = 0.4: 25,192 / 24,319): lb w = 0.4 25,287 / 24,391 (+0.38 / +0.30 %); none w = 0.4 25,728 / 24,720
  (+2.13 / +1.65 %); frag w = 0.001 26,852 / 25,906 (+6.6 / +6.5 %); frag w = 0 31,112 / 29,421 (+23.5 / +21.0 %);
  none w = 0 36,397 / 33,935 (+44.5 / +39.5 %).
- `flow.sh` (v11, 6,320 runs, all valid): no cap 25,192 / 24,319 (longest run 51 / 53); cap 20: 25,641 / 24,614
  (+1.8 / +1.2 %); cap 10: 25,716 / 24,706 (+2.1 / +1.6 %); cap 5: 27,091 / 25,789 (+7.5 / +6.0 %).

### 2026-12-04 19:50 — v11: Epping quality/time curve done

`epping.sh curve-full` with EPPING_M = 580 1700 5400 16000 57000 180000 (v11, PINNED 20, computo-01): 4,740 runs, all
valid, 1 h 14 min. Mean time Epping / beam search (w = 0.4, widths 100 ... 30k): main set 0.93-1.04, imbalanced
0.97-1.04, rectangular 1.02-1.13, filled 0.80-0.91 (one M per width for all sets, fitted on the main set). No
adjustment of M needed. Main set cost 7,887 ... 6,705 for M = 580 ... 180k, above the beam search at width 100 (5,863);
the same on the other three sets. This completes the v11 reruns.

### 2026-12-05 — Repository reduced to the reported experiments

- Result files renamed without version suffixes (`*_v11.csv`, `*_full.csv`, `*_full_canon.csv` -> base names); the
  superseded files (local symmetry, random tie-break with seeds, v10 timed runs, exact 0-1 search, A* pilot) removed
  from the tree (recoverable from the tags experiments-v4 ... v11).
- Scripts keep only the modes that produce the current files (generated job lists checked against every file).
  Removed: LNS, SA, hybrid, diagnostics, `symmetry.sh` (E2; in tag experiments-v10).
- C++ keeps `greedy-paper`, `beam`, `epping`, `astar`; removed LNS, SA, exact 0-1 search, the pilot fill-rate greedy,
  guides fragtr/lbtr, local lane symmetry, --stats-out, --assignment-out, A* decoders. Beam defaults = selected
  configuration. Output identical to the experiments-v11 binary on 325 sampled runs of every experiment and on A*
  (cost and expanded states); regression and invariance tests pass.
- Notebooks read the renamed files and were re-executed; README and experiments/README updated.

### 2026-12-06 11:51 — A* rerun from scratch with the final code

The A* results came from experiments-v4 (3x3) and v5 (2x2), with the upper bound taken as the best cost of any beam
search run. Rerun with the final code so that every reported result comes from one version, and with a reproducible
upper bound: the cost of LCBS with width 10k (`exact.sh`, commit f413469; the job logs record its hash before a
rewrite of the history, e369396, same tree). `exact.sh 2x2` and `3x3` (TIMING=1, 2 shards on computo-01/02, CPU
partition, 180 GB per job, MEMORY_KB=160000000, TIMEOUT=8h; 16 h 57 min and 19 h 21 min of wall-clock time, 15.1 and
17.1 CPU hours of A*; the rest is mostly freeing the state table after each instance, outside the timer).

- 2x2: 120 of 120 optimal, same optima and expanded states as before, 4.6 s in total.
- 3x3: 120 of 120 optimal, same optima as before; the upper bound equals the optimum on 95 instances. On the 110
  instances whose upper bound did not change, the same expanded states and times within -6 / +5 % (median ratio
  0.997). The bound changed on 10: lower on 8 (same or fewer states, 1-16 % faster), higher on 2 (+3 % states and
  +4 % time on one, the same states on the other). Mean (max) time: 12.1 s (18.5 s) with 5 colors, 443 s (715 s)
  with 10, 2,441 s (5,285 s) with 15; at most 1.28e9 expanded states.
- benchmark.ipynb re-executed: every output identical (it uses only the optima).

### 2026-12-06 — Solution files; compact A*

To publish every reported solution for independent verification (Zenodo), the solvers write their solution with
`--solution-out` after the time is taken (the beam search and Epping's DP wrote it before; the reported times were
measured without the option, so they are unaffected), and `write_solution` checks that the file was written.
The A* now keeps a pointer to the parent of every stored state and rebuilds its solution within the measured time,
as the other solvers do; its states are packed in a fixed array of 16, 32 or 64 bytes instead of strings, which
lowers its peak memory from about 111 to 67 bytes per expanded state (3x3, 5 colors) with the same search. Tests:
regression (98 checks), the A* on every 2x2 instance and the 3x3 instances with 5 colors (same cost, optimality flag
and expanded states as the reported files; same output with and without `--solution-out`; every rebuilt solution
accepted by `paintshop verify`), invariance under lane renumbering. Since the A* changed, it is rerun with this
version (`exact.sh 2x2`, `3x3`) and its files replaced; LCBS and RH-DP are rerun untimed only for their solution files
(`solutions.sh`).

Results of the reruns (same machines and protocol as before, two shards of 60 instances): on all 240 instances (2x2
and 3x3) the A* gives the same upper bound, cost, optimality flag and expanded states as the previous files; the 3x3
search takes 21.6 CPU hours in total (32.2 before, ratio 0.67), at most 0.92 h on one instance. It writes 25 solutions
(the 3x3 instances where it improves on its upper bound). The untimed runs of LCBS (1k, 10k) and RH-DP give the cost of
the reported result on all 790 instances of each method; `solutions_index.py` verifies all 2610 solution files.

### 2026-12-06 — Scalability in N: instances and script

The benchmark has only N = 100. `instances/scalability/quadratic_buffer/` holds the 10-color 4x4 and 8x8 groups of
the main set with N = 500 and 1000 (10 instances per group, demand plan `plain`, seeds 1-4; see its SOURCE.md).
`scalability.sh pilot|lcbs|rhdp` runs the selected LCBS (widths 1k and 10k) and RH-DP on them with the timing
protocol; `lcbs` and `rhdp` also write the solutions.

Local check on a 4-core workstation (four runs at a time, each pinned to its own core; not the timing protocol):
every run valid, every solution accepted by `paintshop verify`, the costs of the pilot equal to those of the full
runs, at most 345 MB per run. Mean cost per group (N = 100: the stored results; the costs are deterministic, so the
timed runs must give the same):

| Buffer | N | LCBS 1k | LCBS 10k | RH-DP | LCBS 10k vs RH-DP |
|---|---|---|---|---|---|
| 4x4 | 100 | 29.3 | 28.1 | 36.8 | −23.6 % |
| 4x4 | 500 | 137.6 | 129.1 | 182.7 | −29.3 % |
| 4x4 | 1000 | 273.8 | 257.7 | 367.7 | −29.9 % |
| 8x8 | 100 | 14.0 | 13.0 | 22.0 | −40.9 % |
| 8x8 | 500 | 53.7 | 50.1 | 110.6 | −54.7 % |
| 8x8 | 1000 | 103.0 | 95.0 | 213.2 | −55.4 % |

LCBS 10k is better than RH-DP on each of the 40 instances and never worse than width 1k. From N = 100 to 1000, its
color changes per car go from 0.281 to 0.258 (4x4) and from 0.130 to 0.095 (8x8), while RH-DP stays at about 0.37 and
0.22. The running time grows linearly with N. Under the same conditions this machine reproduces the stored costs of
the N = 100 groups and runs them 1.1 (RH-DP), 1.2-1.3 (LCBS 10k) and 1.6 (LCBS 1k) times faster than the cluster;
scaled by these ratios, LCBS 10k takes 92-94 ms per car on 4x4 and 290-300 ms on 8x8 (94 and 282 at N = 100), and
RH-DP 76-85 and 275-284 ms (79 and 305). Estimated CPU time on the cluster: 20 min for the pilot, 1.8 h for `lcbs` and
1.5 h for `rhdp`; the longest run takes about 5 min, so TIMEOUT=30m is ample. Pending: the timed runs on the cluster.

### 2026-12-07 — Scalability in N: timed runs on the cluster

`scalability.sh pilot`, `lcbs` and `rhdp` ran on the cluster with the timing protocol, one job each, from commit
8210d7b. The code folder there is not a git clone: it was extracted from the GitHub archive of that commit and uses
the binary of the previous folder (main, ed65502), since no C++ file changed between the two commits. Results:
`experiments/scalability/lcbs.csv` and `rhdp.csv` (the pilot is not kept).

- Every cost equals the local check: the 120 full runs and the 12 of the pilot. So do the deterministic counters
  (longest run; windows, truncated windows and expanded states of RH-DP) of the pilot and of the 37 full runs whose
  local row was kept (of the others, the local check kept only the solution file). The costs of the previous entry
  are therefore final. The 120 solution files on the cluster are byte-identical to the local ones, all accepted by
  `paintshop verify` (same SHA-256 over the sorted files).
- The pilot took 20 min of CPU time, and each of its times was within -5 and +10 % of the estimate; the full runs
  repeat the times of the pilot within 1.5 %. CPU time: 1.78 h for `lcbs` and 1.61 h for `rhdp`; the longest run,
  304 s.

Mean CPU time per instance in seconds, and per car in ms (N = 100: the stored results of the main set):

| Buffer | N | LCBS 1k | LCBS 10k | RH-DP |
|---|---|---|---|---|
| 4x4 | 100 | 0.85 (8.5) | 9.38 (93.8) | 7.85 (78.5) |
| 4x4 | 500 | 4.36 (8.7) | 49.6 (99.2) | 42.7 (85.4) |
| 4x4 | 1000 | 8.75 (8.8) | 99.4 (99.4) | 86.2 (86.2) |
| 8x8 | 100 | 2.30 (23.0) | 28.2 (282.1) | 30.5 (304.6) |
| 8x8 | 500 | 12.0 (24.1) | 146.9 (293.8) | 150.9 (301.9) |
| 8x8 | 1000 | 24.2 (24.2) | 295.6 (295.6) | 298.4 (298.4) |

The running time grows linearly with N: the time per car of every method stays within 10 % of its value with
N = 100 (LCBS +3 to +6 %, RH-DP -2 to +10 %). With N = 1000, LCBS 1k takes 9.9 and 12.3 times less than RH-DP, and
LCBS 10k about as long (1.15 and 0.99 times). The table of the paper is generated from these files by
`scripts/make_tables.py` of the paper repository.

### 2026-12-08 — 4x4 optima (task C): pilot

Task C of the work plan: the optima of the 40 instances with a 4x4 buffer and 5 colors (main, initially filled,
imbalanced exponential 0.8 and linear 0.08), with the compact A* and the upper bound of LCBS with width 10k. A group
goes into the paper only if its 10 instances are solved to optimality; the bounds of unsolved instances stay here.
The scripts of the pilot (a mode `pilot-4x4` of `exact.sh`, and options RUSAGE and TIME_BIN of `run_jobs.sh` that run
every job under GNU time, for the peak memory, which the cluster does not record) and its result files were not
merged into main: they are in the branch `astar-4x4` (pull request #5, closed). No change to the C++ sources.

Local preview (not reported), with a build that prints the expanded states at each level of f (not committed), stopped
at 45 million expanded states, on the three pilot instances of the plan and on the instance with the lowest upper bound
of each imbalanced group:

| Instance | UB | Expanded states per complete level of f | Peak bytes per expanded state |
|---|---|---|---|
| quadratic 0 | 13 | 0.04M, 0.34M, 3.5M, 26.2M (f = 5–8) | 215 |
| quadratic 1 | 15 | 0.30M, 1.7M, 9.5M (f = 5–7) | 247 |
| initially filled 0 | 20 | 0.21M, 4.4M (f = 9–10) | 252 |
| linear 0.08, 0 | 12 | 0.03M, 0.20M, 2.7M, 32.7M (f = 5–8) | 207 |
| exponential 0.8, 1 | 13 | 0.08M, 0.55M, 3.4M, 25.6M (f = 5–8) | 201 |

Each level had 5.6 to 22 times the expanded states of the previous one (on 3x3 with 5 colors the factor falls below 2
after four levels). At these bytes per state the plan's cap of 1200 million expanded states does not fit in 160 GB, and
a run that runs out of memory writes no row (neither states nor lower bound); so the pilot used a cap of 400 million,
and the two imbalanced instances were added so that it covers the four groups.

Cluster: the five runs in sequence in one job on a CPU node (`exact.sh pilot-4x4`, TIMING=1, MAX_STATES_MILLIONS=400,
MEMORY_KB=160000000, TIMEOUT=210m), with the scripts of 0fcd716 and the binary of the A* rerun (main ed65502; the C++
sources have not changed since). A first attempt with the scripts of 6c6845c, one job per instance, failed at the start:
the compute nodes have no /usr/bin/time (the login node has it; TIME_BIN takes a copy of it), and the account rejected
two of the five jobs (AssocMaxSubmitJobLimit). Results (branch `astar-4x4`, `experiments/exact/pilot_4x4/`; the reports of GNU time were not committed, since they
contain the paths of the account):

| Instance | UB | Lower bound | Levels left | Time of the A* | Peak memory | Bytes per expanded state |
|---|---|---|---|---|---|---|
| quadratic 0 | 13 | 10 | 3 | 1,438 s | 71.8 GB | 179 |
| quadratic 1 | 15 | 10 | 5 | 1,494 s | 76.5 GB | 191 |
| initially filled 0 | 20 | 13 | 7 | 1,506 s | 85.9 GB | 215 |
| linear 0.08, 0 | 12 | 10 | 2 | 1,210 s | 54.4 GB | 136 |
| exponential 0.8, 1 | 13 | 10 | 3 | 1,282 s | 56.4 GB | 141 |

Every run stopped at the cap (optimal=0). Levels left = UB − lower bound: the levels of f the A* would still have to go
through to prove the upper bound optimal. 0.27 to 0.33 million expanded states per second; exit status 0 and empty
stderr. Peak memory: maximum resident set size reported by GNU time.

By the plan, a run stopped by the cap is repeated on the LM node (754 GB) with a cap set from the measured bytes per
state: 3.5 to 5.5 billion expanded states, 9 to 14 times the pilot (about 4 to 5 h per instance). At the growth per
level of the preview that is about one more level, against 2 to 7 left. Linear 0.08, 0 (2 left) fits only if levels
10 and 11 grow by at most 3.3 to 5.5 times each (for a level 9 of 364 to 150 million expanded states; its size is not
known), while the levels before grew 7.7 to 13.5 times. And a group counts only with its 10 instances: upper bound minus
root bound is 7–9 in linear 0.08 (four instances with upper bound 14, two levels more than instance 0), 8–11 in
exponential 0.8, 8–12 in the main set and 13–15 in initially filled. Unless the optima are well below the upper bounds,
no group can be completed.

LM node (2026-12-13): to check this directly, one run of linear 0.08, instance 1 (upper bound 14, root bound 5; one of
its four instances with the most levels to go through, in the group with the fewest levels left), in one exclusive job
on an LM node, with the binary of main ed65502, a cap of 3,500 million expanded states (about 476 GB at the 136 bytes
per state of the pilot) and a limit of 740 GB on the virtual memory. It stopped at the cap: lower bound 12, 2 levels
left, 17,746 s of A* (4.9 h), peak resident memory 479 GB (read from /proc every minute, since the cluster does not
record it), that is, 137 bytes per expanded state. Freeing the memory before writing the result took about 40 more
minutes. With 8.75 times the expanded states of the pilot, the A* did not complete level 12, and proving the upper bound
needs levels 12 and 13 complete; linear 0.08 is out, and so are the other groups, which have more levels left.

Decision: task C is closed. The paper keeps the optima of 2x2 and 3x3
only; of 4x4 it only says that the A* proved no optimum within 3.5 billion expanded states, with the memory of the LM
run (revision of 2026-12-22). The bounds above stay only here.

### 2026-12-21 — Sensitivity to w on the benchmark

LCBS with β = 1000 and the selected configuration except w, for w ∈ {0.2, 0.3, 0.4, 0.5, 0.7}, on the 790 benchmark
instances (code of main 7f1ba07). The costs with w = 0.4 equal those of `experiments/beam/`. Results in
`experiments/beam/w_sensitivity_benchmark_beta1000.csv`; quoted in the ablation section of the paper. Only costs are
reported, since the times were not measured under the timing protocol.
