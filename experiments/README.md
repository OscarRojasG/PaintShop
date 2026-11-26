# Experiments

Raw results: one line per run, in the output format of `build/paintshop`
(`<instance> <solver> key=value ...`). Tables generated from them by `scripts/analysis/` are in `tables/`.

All the files below were produced during the pilot (November 2026) by an earlier, single-file version of the code
(`ps.cpp`, `sa.cpp`, `exact.cpp`, `astar*.cpp`) that the current `src/` reorganizes without changing the algorithms.
They were converted to the current format with `scripts/utils/convert_legacy_results.py`, which only renames keys,
solver names and instance paths; the values are unchanged. The regeneration of every table from these files was
checked against the tables of the pilot, number by number.

| Folder / file | Runs | Script | Notes |
|---|---|---|---|
| `greedy/greedy_paper_quadratic.txt` | greedy-paper, main set | `greedy.sh` | |
| `greedy/greedy_paper_other_sets.txt` | greedy-paper, other three sets | `greedy.sh` | |
| `greedy/greedy_fill_quadratic.txt` | greedy-fill, main set | `greedy.sh` | pilot heuristic, superseded by greedy-paper |
| `beam_lbtr/beam_lbtr_quadratic.txt` | beam, guide lbtr, β ∈ {100, 1k, 10k}, main set | `beam.sh` | (1) |
| `beam_fragtr/beam_fragtr_quadratic.txt` | beam, guide fragtr, β ∈ {1k, 10k}, main set | `beam.sh` | proposed method |
| `beam_fragtr/beam_fragtr_other_sets.txt` | beam, guide fragtr, β ∈ {1k, 10k}, other sets | `beam.sh` | |
| `ablation/beam_none_quadratic.txt` | beam without guide, β ∈ {1k, 10k}, main set | `beam.sh` | |
| `flow/beam_lbtr_b1000.txt` | beam lbtr 1k, main and initially filled sets | `flow.sh` | (1) |
| `flow/beam_lbtr_b1000_run_cap.txt` | beam lbtr 1k with run caps K ∈ {∞, 20, 10, 5} | `flow.sh` | |
| `exact/exact_2x2.txt` | exact, 2×2 of the main set | `exact.sh` | |
| `exact/exact_2x2_rerun.txt` | exact, 2×2 (10 instances) | — | rerun with a 600 s limit; same optima |
| `exact/exact_3x3_attempt.txt` | exact, 3×3 of the main set, 900 s / 9 GB | — | 5 colors solved; 10 and 15 colors unsolved (`status=unsolved`) |
| `exact/astar_3x3_quadratic.txt` | A*, 3×3 with 10 and 15 colors, main set | `exact.sh` | large-memory machine |
| `exact/astar_3x3_other_sets.txt` | A*, 3×3 of the other sets | `exact.sh` | 50 of 90; (2) |
| `epping/epping_quadratic.txt` | epping, select ∈ {cost, bound}, w ∈ {4, 6, 8} | `epping.sh` | |
| `decoder_completeness/astar_decoder_{A,B,C}_2x2.txt` | A* with restricted decoders, 2×2 | `decoder_completeness.sh` | (3) |
| `sa/sa_tuning_round{1,2}.txt` | sa, tuning on 6 instances, 60 s | `sa.sh` | (4) |
| `sa/sa_60s.txt` | sa, 60 s, seed 1, main set | `sa.sh` | (4), (5) |
| `sa/sa_time_matched.txt` | sa, time of beam 10k, seeds 1–5, main set | `sa.sh` | (4), (6) |
| `lns/lns_tuning.txt`, `lns/lns_tuning_round2.txt` | lns, tuning on the 6 SA tuning instances, 30 s | `lns.sh tuning` | (7) |
| `lns/lns_60s.txt` | lns, 60 s, seed 1, windows 20–60, repair width 100, main set | `lns.sh` | (7) |
| `hybrid/hybrid_{tuning,60s}.txt` | beam 1k + sa 55 s from its assignment | `hybrid.sh` | discarded method |
| `literature/lutz2025/` | results published by Lutz, Stappert et al. | — | see its `SOURCE.md` |

Notes:

1. Produced by the first version of the beam search. Later versions (all the other beam files, including the proposed
   fragtr runs, and the current code) add the current exclusive run (`last`, `run`) to the duplicate-detection key,
   even without a run cap, so states that differ only in the run are not merged. The current code reproduces 72 of
   the 170 lbtr runs with width 1k of these files and gives a sum of group means of 608.2 instead of 602.2 (the
   `run_cap=0` lines of `flow/beam_lbtr_b1000_run_cap.txt` were produced by the current version). For the other
   deterministic files, every run that was rerun during the reorganization (all of greedy, exact 2×2, beam fragtr and
   none with width 1k, a subset of the rest) was reproduced exactly.
2. The 40 missing runs finished, but their lines were lost because two machines appended to the same file on a shared
   file system. They must be rerun (`scripts/experiments/exact.sh <instances>`).
3. Legacy lines store `beam_cost` (the beam search cost used to set the bound, equal to the optimum on 2×2) and
   `cost` (the best cost reachable with the decoder).
4. The SA stops on wall-clock time (10 parallel processes on a 12-core machine), so reruns give slightly different
   costs. Legacy lines do not record the seed.
5. Produced before the rule "the final solution is never worse than the start" was added to the SA.
6. The time limit of each instance is the time of `beam_fragtr_quadratic.txt` (β = 10k) rounded to the nearest second
   (minimum 1 s).
7. Produced by the current code (November 2026), 3 parallel processes on a 4-core machine. Wall-clock limit, so reruns
   give slightly different costs (the configuration 20–60 / 100 appears in both tuning rounds with sums 166 and 165).
   The 6 tuning instances belong to the main set, as for the SA.
