# PaintShop

Code and experimental results for the **paint shop problem with a multi-lane FIFO buffer**, fully flexible variant
([Stappert, Lutz, Brammer and Neumann, EJOR 2026](https://arxiv.org/abs/2504.02644)).

A sequence of N cars arrives at the paint shop and passes through a buffer of L FIFO lanes. At every step, either the
next car is stored at the back of a lane that is not full, or the car at the front of a non-empty lane is sent to
the paint shop. The goal is to minimize the number of color changes in the output sequence (the first car counts as
a change). The full formulation is in [docs/formulation.md](docs/formulation.md).

The proposed method is a deterministic **beam search** over the full operation space, guided by a fragmentation lower
bound. On the 790 public instances of Stappert et al. it improves on every method of the paper, and it is compared
with exact optima, with an adaptation of Epping's (2004) rolling-horizon dynamic programming and with a simulated
annealing over lane assignments.

## Methods

| Solver | Description |
|---|---|
| `beam` | **Proposed.** Beam search over store/retrieve decisions with forced greedy retrievals, duplicate detection and lane symmetry. Nodes are ranked by cost + fragmentation bound + 10⁻³ · transitions inside the lanes (`--guide fragtr`). Other guides are kept for the ablation. |
| `lns` | Large neighborhood search started from the beam search (width 1k). Each iteration removes a window of consecutive decisions and rebuilds it with a narrow beam search that must reach the same buffer state at the end of the window (tracking which cars stay in which lane), so the rest of the solution is kept. Non-worsening repairs are accepted. |
| `sa` | Simulated annealing over the lane assignment of every car. Each assignment is decoded by a dynamic program that finds its best retrieval schedule, so the representation is complete. |
| `epping` | Rolling-horizon exact DP adapted from Epping (2004, ch. 8) to the fully flexible variant. |
| `greedy-paper` | Greedy and fill-rate greedy heuristics of Stappert et al. (supplementary material, Appendix J), implemented literally. |
| `greedy-fill` | Our first reading of the fill-rate greedy, used in the pilot. |
| `exact` | Exact uniform-cost search with 0-1 costs (2×2 buffers). |
| `astar` | Exact A* with the fragmentation bound (3×3 buffers). With `--decoder A\|B\|C`, it measures the best cost reachable by restricted lane-assignment decoders. |

## Repository structure

```
src/            C++ sources
  core/           instance reader, state and transitions, solution verification, lower bounds
  solvers/        one class per method (common interface in solver.hpp; factory.cpp builds them from the CLI)
  utils/          command-line options, timer, result line
  main.cpp        command-line entry point
instances/      benchmark instances (stappert2026/: the four sets of Stappert et al.)
experiments/    raw results of every experiment (one line per run) and the tables generated from them (tables/)
scripts/
  experiments/    one script per experiment, writing to experiments/
  analysis/       Python scripts that generate the tables in experiments/tables/ from the raw results
  utils/          maintenance scripts
docs/           problem formulation, research log and references
```

## Installation

Tested on Linux with GCC 13, CMake 3.28 and Python 3.14.

```bash
git clone git@github.com:OscarRojasG/PaintShop.git
cd PaintShop
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

The executable is `build/paintshop`. It is compiled with `-march=native` (option `PAINTSHOP_NATIVE`), as the reported
results were.

The analysis scripts need Python with SciPy:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
build/paintshop <solver> <instance.mix> [--option value ...]
```

For example:

```bash
build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --beta 10000 --guide fragtr
build/paintshop sa instances/stappert2026/quadratic_buffer/instance_15_6_100_3.mix --time-limit 60 --seed 1
build/paintshop astar instances/stappert2026/quadratic_buffer/instance_10_3_100_0.mix --ub 40
```

Run `build/paintshop` without arguments to list every solver and its options. Each run prints one line with the
instance, the solver and `key=value` fields, for example:

```
instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix beam beta=10000 guide=fragtr run_cap=0 cost=30 valid=1 time=31.06 max_run=16
```

`cost` is the number of color changes and `valid=1` means that the solution was replayed and its cost recomputed
independently.

## Reproducing the results

### Tables

The raw results of all the experiments are included in `experiments/`, so the tables can be regenerated directly:

```bash
cd scripts/analysis
python main_results.py
```

| Script | Table (in `experiments/tables/`) |
|---|---|
| `calibration.py` | Absolute values of the paper (5 min) implied by its ARPD and our reimplementation of its greedy heuristics |
| `main_results.py` | Beam search (lbtr and fragtr guides, widths 1k and 10k) against the best results of the paper at 5 min and 10 h, main set |
| `other_sets.py` | Beam search on the other three sets, against the best results of the paper at 5 min |
| `literature_comparison.py` | Per-instance comparison with the RL, greedy and Gurobi results published by the authors |
| `optimality.py` | Gap of the beam search to the exact optima (2×2 and 3×3) |
| `ablation.py` | Beam search guides (none / lbtr / fragtr) and Epping's DP |
| `sa_comparison.py` | Simulated annealing against the beam search: 60 s, and with the time of the beam search on each instance (5 seeds, Wilcoxon with Holm correction) |
| `decoder_completeness.py` | Best cost reachable with restricted lane-assignment decoders |
| `flow.py` | Longest exclusive store/retrieve run and the cost of capping it |
| `lns_comparison.py` | Large neighborhood search: tuning, and 60 s against the beam search (10k) and the SA (60 s), with Wilcoxon and Holm correction and the gap to the optima |
| `hybrid.py` | Beam search followed by simulated annealing (discarded) |

### Experiments

Each script in `scripts/experiments/` runs one experiment in parallel and writes its raw results to `experiments/`.
Existing result files are never overwritten unless `OVERWRITE=1` is set; to rerun an experiment without touching
the reported results, set another output directory:

```bash
OUT_DIR=/tmp/rerun JOBS=8 scripts/experiments/beam.sh
```

| Script | Experiments |
|---|---|
| `greedy.sh` | Greedy heuristics of the paper on every set; pilot fill-rate greedy |
| `beam.sh` | Beam search with the lbtr and fragtr guides on every set; ablation without guide |
| `epping.sh` | Epping's rolling-horizon DP (6 configurations) |
| `exact.sh` | Exact optima of the 2×2 instances; with `--all` or a list of instances, A* on 3×3 (needs more than 100 GB of memory for 15 colors) |
| `decoder_completeness.sh` | Restricted decoders A, B and C on 2×2 |
| `sa.sh` | Simulated annealing: tuning, 60 s, and time-matched with 5 seeds |
| `lns.sh` | Large neighborhood search: tuning (`lns.sh tuning`) and 60 s on the main set |
| `hybrid.sh` | Beam search followed by simulated annealing |
| `flow.sh` | Longest exclusive run and run caps |

The beam search, Epping's DP, the greedy heuristics and the exact methods are deterministic: rerunning them gives the
same costs. The simulated annealing and the large neighborhood search stop on wall-clock time, so their results depend on the machine and on the load;
in both, `--max-iterations` replaces the clock with an iteration count for reproducible runs.

With GCC on Linux, the deterministic solvers reproduce the stored results exactly (`ctest --test-dir build` runs a
quick check). Another compiler or standard library may resolve ties differently (`std::nth_element` in the beam
search, hash-table order in Epping's DP) and change some costs slightly. The experiment scripts need GNU tools
(`timeout`, `nproc`, `realpath`); on macOS install coreutils, on Windows use WSL.

See [experiments/README.md](experiments/README.md) for the provenance of each result file.

## Instances

The instances of Stappert et al. are distributed under the CC BY 4.0 license
([Mendeley Data, doi:10.17632/zbg64f6vb3.1](https://doi.org/10.17632/zbg64f6vb3.1)); see
[instances/stappert2026/SOURCE.md](instances/stappert2026/SOURCE.md).
