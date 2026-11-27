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
| `lns` | Large neighborhood search (contributed in pull request #1). Starts from the beam search; each iteration removes a window of consecutive decisions and rebuilds it with a narrow beam search that must reach the same buffer state at the end of the window, with every car in the same position, so the rest of the solution is kept. Repairs that are not worse are accepted. |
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
instances/      benchmark instances (stappert2026/: the four sets of Stappert et al.) and a validation set with the
                same structure (validation/), used only to choose the configuration of the methods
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
results were. The solvers are deterministic (the random tie-break is a seeded hash of the state), and the regression
test (`python tests/regression.py`) reproduces the stored results exactly on two machines with different CPUs (the
server where they were obtained and a workstation).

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

Run `build/paintshop` without arguments to list every solver and its options. Each run prints one CSV row with the
instance, the solver and the solver's columns; `build/paintshop header <solver>` prints the matching header:

```
$ build/paintshop header beam
instance,solver,beta,guide,run_cap,tie_break,cost,valid,time,max_run
$ build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --beta 300
instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix,beam,300,fragtr,0,key,35,1,1.43,15
```

`cost` is the number of color changes and `valid=1` means that the solution was replayed and its cost recomputed
independently. The beam search, the SA and Epping's DP can write the solution (every operation, including the
forced greedy retrievals) with `--solution-out FILE`, and any solution file can be checked independently:

```bash
build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --solution-out sol.csv
build/paintshop verify instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix sol.csv   # valid=1 cost=...
```

New instances (e.g. longer sequences for scalability experiments) can be generated with the procedure of Stappert
et al.:

```bash
python scripts/utils/generate_instances.py --colors 10 --lanes 4 --capacity 4 --length 1000 --count 10 \
    --seed 1 --out instances/scalability/quadratic_buffer
```

## Reproducing the results

### Tables

The raw results of all the experiments are included in `experiments/` (one CSV file per experiment and instance set),
so the tables can be regenerated directly:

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
| `selection.py` | Configuration of every method selected on the validation set |
| `tie_break.py validation\|benchmark` | Tie-break rules of the beam search (fragtr and lbtr), against a random tie-break (5 seeds); selection of the rule on the validation set |
| `sa_comparison.py` | Simulated annealing against the beam search: 60 s, and with the time of the beam search on each instance (5 seeds, Wilcoxon with Holm correction) |
| `flow.py` | Longest exclusive store/retrieve run and the cost of capping it |
| `hybrid.py` | Beam search followed by simulated annealing (discarded) |

### Experiments

Each script in `scripts/experiments/` runs one experiment and writes its raw results to the experiments directory.
Existing result files are never overwritten unless `OVERWRITE=1` is set; to rerun an experiment without touching
the reported results, set another output directory:

```bash
EXPERIMENTS_DIR=/tmp/rerun JOBS=8 scripts/experiments/beam.sh other
```

All paths of inputs and outputs (instances, experiments, logs) are set in `settings.env`, relative to `DATA_DIR`
(by default, the repository). To keep the data elsewhere on a machine (e.g. a large disk), write the new values in
`settings.local.env`, which is not tracked by git:

```bash
echo "DATA_DIR=/path/to/data/PaintShop" > settings.local.env   # then copy instances/ there
```

| Script | Experiments |
|---|---|
| `greedy.sh` | Greedy heuristics of the paper on every set; pilot fill-rate greedy |
| `beam_tuning.sh` | Calibration of the beam search on the validation set (bound × transition weight × tie-break) |
| `beam.sh main\|other\|ablation` | Selected beam search, widths 1k and 10k, 5 seeds: main set (timed), other sets, ablation of the bound and the transition weight |
| `tie_break.sh` | Sensitivity of the results to the tie-break rule (benchmark) |
| `epping.sh` | Epping's rolling-horizon DP (6 configurations) |
| `exact.sh` | Exact optima of the 2×2 instances; with `--all` or a list of instances, A* on 3×3 (needs more than 100 GB of memory for 15 colors) |
| `sa.sh` | Simulated annealing (discarded: preliminary scan only) |
| `lns.sh` | Large neighborhood search (discarded): preliminary scan, and the final comparison with a wider beam search at the same time |
| `hybrid.sh` | Beam search followed by simulated annealing (discarded) |
| `flow.sh` | Longest exclusive run and its cap (exact feasibility pruning, no parameter) |
| `run_all.sh select\|costs\|timed\|final` | Calibration on the validation set, then the benchmark (except A* on 3×3 and the discarded methods) |

Jobs that fail (error, time or memory limit) are listed in `<output>.csv.failed`.

Times are CPU time of the process (`clock_gettime(CLOCK_PROCESS_CPUTIME_ID)`, see `src/utils/timer.hpp`); the solvers
are single-threaded. Experiments whose times are reported, or whose results depend on time (the simulated annealing
stops on CPU time), run with a timing protocol: one process at a time, pinned to one core, on an exclusive machine
(`TIMING=1`, see `scripts/experiments/run_jobs.sh`; `SHARD=k/n` splits such an experiment across machines and
`merge_shards.sh` joins the parts). The reported experiments were run on the nodes of a computing cluster
(2 × Intel Xeon Gold 6148, GCC 9.4).

The beam search, Epping's DP, the greedy heuristics and the exact methods are deterministic: rerunning them gives the
same costs. The simulated annealing and the LNS depend on time, so their results vary slightly between machines; in
both, `--max-iterations` replaces the clock with an iteration count for reproducible runs.

Ties are broken by a strict total order (score, then the state itself), so the deterministic solvers do not depend
on the standard library or on the order in which states are generated; `ctest --test-dir build` checks that the
build reproduces a sample of the stored results. The experiment scripts need GNU tools (`timeout`, `nproc`,
`realpath`); on macOS install coreutils, on Windows use WSL.

See [experiments/README.md](experiments/README.md) for the provenance of each result file.

## Instances

The instances of Stappert et al. are distributed under the CC BY 4.0 license
([Mendeley Data, doi:10.17632/zbg64f6vb3.1](https://doi.org/10.17632/zbg64f6vb3.1)); see
[instances/stappert2026/SOURCE.md](instances/stappert2026/SOURCE.md).
