# Experiments

Raw results: one CSV file per experiment and instance set, one row per run, in the output format of
`build/paintshop` (`instance,solver,<columns of the solver>`; see `build/paintshop header <solver>`). Files produced before the tag
`experiments-v11` have an extra last column, `symmetry` (always `full`, except in `symmetry/validation_curve.csv`);
the current binary no longer writes it, since full lane symmetry is the only option. The tables,
the figure data and the numbers of the paper are generated from them by `scripts/paper/make_paper.py`.

Unless stated otherwise in the table, every file was produced by the scripts in `scripts/experiments/` on the nodes
of a computing cluster (2 × Intel Xeon Gold 6148, GCC 9.4).
Times are CPU time of the process: with the timing protocol of `run_jobs.sh` (TIMING=1, one process per machine) for
every reported time, and with PINNED processes (20 per machine, each on its own core) for the quality/time curves.
**Every configuration was chosen on the validation set** (`instances/validation/`, files `*/validation_*.csv`) with
rules fixed before running; the benchmark was used only to report. LCBS and RH-DP use full lane
symmetry in every file. The results of the pilot are in the git tag `pilot`.

| File | Runs | Script |
|---|---|---|
| `beam_tuning/validation_prelim.csv` | beam, bound × w ∈ {0, 1e-4 … 1}, width 1k, main validation set (sets the range of w) | `beam_tuning.sh prelim` |
| `beam_tuning/validation_b1000.csv` | beam, bound × w × tie-break, width 1k, four validation sets (selects the configuration) | `beam_tuning.sh tune` |
| `epping/validation_epping_all_sets.csv` | epping, end-state rule × window, four validation sets (selects the configuration) | `epping.sh validation` |
| `epping/validation_budget_fit.csv` | epping (bound, 6), M from 500 to 300k, main validation set, PINNED (chooses the M of the curve) | `epping.sh budget-fit` |
| `beam/beam_quadratic.csv`, `beam/beam_other_sets.csv` | selected beam search, widths 1k and 10k, timed | `beam.sh main`, `other` |
| `beam/beam_small_widths.csv` | selected beam search, widths 1–100, four sets, timed | `beam.sh small` |
| `beam/quality_time_all_sets.csv` | beam, w ∈ {0.4, 0.001}, widths 100–30k, four sets, PINNED (w = 0.001 not reported) | `beam.sh curve` |
| `beam/w_sensitivity_benchmark_beta1000.csv` | selected beam search with w ∈ {0.2, 0.3, 0.4, 0.5, 0.7}, width 1k, four sets; only the costs are used (run outside the cluster, not timed; the costs with w = 0.4 equal those of `beam/`) | `build/paintshop beam <instance> --beta 1000 --tr-weight <w>` |
| `ablation/beam_ablation.csv` | beam with each other bound and weight, widths 1k and 10k, four sets | `beam.sh ablation` |
| `flow/beam_run_cap.csv` | beam with a cap K on the longest exclusive run, four sets | `flow.sh` |
| `epping/epping_benchmark.csv` | epping (bound, 6), four sets, timed | `epping.sh benchmark` |
| `epping/quality_time_all_sets.csv` | epping (bound, 6), six budgets M, four sets, PINNED | `epping.sh curve` |
| `greedy/greedy_paper_quadratic.csv`, `…_other_sets.csv` | the greedy heuristics of the paper, reimplemented | `greedy.sh` |
| `exact/astar_2x2.csv`, `exact/astar_3x3.csv` | A* (reported optima), every 2×2 and 3×3 instance, timed; upper bound from LCBS with width 10k | `exact.sh 2x2`, `3x3` |
| `exact/astar_4x4_lm.csv` | A* on one 4×4 instance (linear 0.08, instance 1, upper bound 14) with a cap of 3,500 million expanded states, on a machine with 768 GB of RAM; it stopped at the cap with lower bound 12. `max_rss_kb`: peak resident memory, read from /proc every minute (see the research log, task C) | `build/paintshop astar <instance> --ub 14 --max-states-millions 3500` |
| `scalability/lcbs.csv`, `scalability/rhdp.csv` | selected beam search (widths 1k and 10k) and epping (bound, 6) on the longer sequences of `instances/scalability/` (10 colors, 4×4 and 8×8 buffers, N = 500 and 1000), timed | `scalability.sh lcbs`, `rhdp` |
| `solutions/` | solution files (every operation) of LCBS 1k and 10k, RH-DP and the A*, `optimal/` and `index.csv` (checked by `scripts/utils/solutions_index.py`); `lcbs_runs.csv`, `rhdp_runs.csv`: the result rows of those runs; `solutions/scalability/`: those of the scalability set, written by its timed runs (not in `index.csv`) | `solutions.sh lcbs`, `rhdp`; `exact.sh` (A*); `scalability.sh lcbs`, `rhdp` |
| `tie_break/benchmark_tie_break.csv` | beam (frag, w = 0.4) with every tie-break rule, four sets (not reported) | `tie_break.sh` |
| `symmetry/validation_curve.csv` | beam with local vs full lane symmetry at equal time, subset of the validation set (not reported; it made full symmetry the standard) | `symmetry.sh` in tag `experiments-v10` |
| `literature/lutz2025/` | results published by Stappert, Lutz, Goby and Neumann (C&IE 2026) | — (see its `SOURCE.md`) |
