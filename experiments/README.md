# Experiments

Raw results: one CSV file per experiment and instance set, one row per run, in the output format of
`build/paintshop` (`instance,solver,<columns of the solver>`; see `build/paintshop header <solver>`). Tables and figures are
generated from them by the notebooks in `notebooks/`.

Every file except `exact/astar_3x3.csv` and `literature/` was produced by `scripts/experiments/run_all.sh` with the
code of this commit, on the nodes of a computing cluster (2 × Intel Xeon Gold 6148, GCC 9.4), with the timing
protocol of `run_jobs.sh` (TIMING=1) for every experiment whose times are reported or that depends on time. **Every configuration was chosen on the validation set**
(`instances/validation/`, files `*/validation_*.csv`, selection in `notebooks/validation.ipynb`) with rules fixed before
running; the benchmark was used only to report. The results of the pilot, before the fixes to the duplicate
detection of the beam search, are in the git tag `pilot`.

| File | Runs | Script |
|---|---|---|
| `greedy/greedy_paper_quadratic.csv` | greedy-paper, main set | `greedy.sh` |
| `greedy/greedy_paper_other_sets.csv` | greedy-paper, other three sets | `greedy.sh` |
| `greedy/greedy_fill_quadratic.csv` | greedy-fill (pilot heuristic), main set | `greedy.sh` |
| `beam_lbtr/beam_lbtr_quadratic.csv` | beam, guide lbtr, β ∈ {100, 1k, 10k}, main set | `beam.sh` |
| `beam_fragtr/beam_fragtr_quadratic.csv` | beam, guide fragtr (proposed), β ∈ {1k, 10k}, main set | `beam.sh` |
| `beam_fragtr/beam_fragtr_other_sets.csv` | beam, guide fragtr, β ∈ {1k, 10k}, other sets | `beam.sh` |
| `ablation/beam_none_quadratic.csv` | beam without guide, β ∈ {1k, 10k}, main set | `beam.sh` |
| `tie_break/validation_*.csv` | beam, 6 tie-break rules + random (5 seeds), validation set: fragtr 1k on every set and 10k on the main set; lbtr 1k and 10k on the main set. Selects the rule of each guide | `tie_break.sh validation` |
| `tie_break/benchmark_*.csv` | same runs on the benchmark (sensitivity only, not used to choose) | `tie_break.sh benchmark` |
| `flow/beam_lbtr_b1000.csv` | beam lbtr 1k, main and initially filled sets | `flow.sh` |
| `flow/beam_lbtr_b1000_run_cap.csv` | beam lbtr 1k with run caps K ∈ {∞, 20, 10, 5} | `flow.sh` |
| `exact/exact_2x2.csv` | exact 0-1 search, 2×2 of the main set | `exact.sh` |
| `exact/astar_3x3.csv` | A*, 3×3 of every set | `exact.sh` (see below) |
| `epping/validation_epping_quadratic.csv` | epping, the 6 configurations, validation set (selects the reported one) | `epping.sh validation` |
| `epping/epping_quadratic.csv` | epping, select ∈ {cost, bound}, w ∈ {4, 6, 8}, main set | `epping.sh benchmark` |
| `decoder_completeness/astar_decoder_{A,B,C}_2x2.csv` | A* with restricted decoders, 2×2 | `decoder_completeness.sh` |
| `sa/validation_tuning.csv` | sa, 76 configurations (t0 × tf × decoder width), 17 validation instances, 60 s, seeds 1–5 (selects the configuration) | `sa.sh tune` |
| `sa/sa_60s.csv` | sa, 60 s, seeds 1–5, main set | `sa.sh run` |
| `sa/sa_time_matched.csv` | sa, time of beam 10k (rounded, at least 1 s), seeds 1–5, main set | `sa.sh run` |
| `literature/lutz2025/` | results published by Lutz, Stappert et al. | — (see its `SOURCE.md`) |

Notes:

- **A\* on 3×3 (`exact/astar_3x3.csv`).** The runs with 10 and 15 colors need up to ~1.3e9 states (more than 100 GB of
  memory) and were made on a large-memory machine with the pilot code, whose A* is the same algorithm as the current
  `astar --decoder full` (same optimum and same number of expanded states on every instance compared). Their lines were
  converted with `scripts/utils/convert_legacy_astar.py` (values unchanged; the upper bound used was not recorded, so
  `ub` is empty). The 5-color instances of the main set were run with the current code (`exact.sh <instances>`).
  The optimum does not depend on the upper bound or on the beam search results, so these runs remain valid.
- **Times** are CPU time of the process. **Simulated annealing:** it stops on CPU time, so reruns give slightly
  different costs; `--max-iterations` gives reproducible runs.
