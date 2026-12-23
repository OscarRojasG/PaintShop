# PaintShop

Code, instances and experimental results of the paper *Lane-Color Beam Search for the paint shop problem with
flexible multi-lane buffers*, on the **paint shop problem with a multi-lane FIFO buffer**, fully flexible variant
([Stappert, Lutz, Brammer and Neumann, EJOR 2026](https://doi.org/10.1016/j.ejor.2025.12.017)).

A sequence of N cars arrives at the paint shop and passes through a buffer of L FIFO lanes. At every step, either the
next car is stored at the back of a lane that is not full, or the car at the front of a non-empty lane is sent to
the paint shop. The goal is to minimize the number of color changes in the output sequence (the first car counts as
a change). The full formulation is in [docs/formulation.md](docs/formulation.md), and an illustrated guide to the
problem, the methods and the code in [docs/visual_guide.md](docs/visual_guide.md).

![One moment of the process: the remaining input sequence, a buffer of three FIFO lanes and the output so far. S
stores the next car at the back of a lane; R sends the front car of a lane to the paint shop.](docs/figures/problem.svg)

The proposed method, LCBS, is a deterministic **beam search** over the full operation space, guided by a
fragmentation lower bound and the color changes within the lanes. On the 790 public instances of Stappert et al.
it improves on every method of their paper, and it is compared with exact optima and with an adaptation of Epping's
(2004) rolling-horizon dynamic programming (RH-DP).

## Methods

| Solver | Description |
|---|---|
| `beam` | **Proposed (LCBS).** Beam search over store/retrieve decisions with forced greedy retrievals, duplicate detection and full lane symmetry (states that differ only by a permutation of lanes are merged). Nodes are ranked by cost + fragmentation bound + 0.4 · color changes within the lanes, then by the number of cars in the buffer (`--guide frag --tr-weight 0.4 --tie-break fill`, the defaults). The other guides and tie-breaks are used by the calibration and the ablation. |
| `epping` | **RH-DP.** Rolling-horizon exact DP adapted from Epping (2004, ch. 8) to the fully flexible variant, with full lane symmetry. |
| `greedy-paper` | Greedy and fill-rate greedy heuristics of Stappert et al. (supplementary material, Appendix J), implemented literally. |
| `astar` | Exact A* with the fragmentation bound, given an upper bound (optima of the 2×2 and 3×3 instances). |

## Repository structure

```
src/            C++ sources
  core/           instance reader, state and transitions, solution verification, lower bounds
  solvers/        one class per method (common interface in solver.hpp; factory.cpp builds them from the CLI)
  utils/          command-line options, timer, result line
  main.cpp        command-line entry point
instances/      benchmark instances (stappert2026/: the four sets of Stappert et al.), a validation set with the
                same structure (validation/), used only to choose the configuration of the methods, and longer
                sequences for the scalability experiment (scalability/)
experiments/    raw results of every experiment (one line per run)
scripts/
  experiments/    one script per experiment, writing to experiments/
  paper/          tables, figure data and numbers of the paper, generated from experiments/
  utils/          instance generators, drawing of solutions and the figures of the visual guide
tests/          regression and invariance tests
docs/           problem formulation, visual guide (figures in figures/), research log and references
```

## Installation

Tested on Linux with GCC 13, CMake 3.28 and Python 3.14.

```bash
git clone git@github.com:OscarRojasG/PaintShop.git
cd PaintShop
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
```

The executable is `build/paintshop`. It is compiled with `-march=native` by default (option `PAINTSHOP_NATIVE`). The
solvers are deterministic (the random tie-break of the calibration is a seeded hash of the state), and the regression
test (`python tests/regression.py`) reproduces the stored results exactly on two machines with different CPUs (the
cluster where they were obtained and a workstation).

The scripts of the paper and the figures of the visual guide need Python with pandas, SciPy and matplotlib:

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
build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --beta 10000
build/paintshop epping instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --select bound --window 6
build/paintshop astar instances/stappert2026/quadratic_buffer/instance_10_2_100_0.mix --ub 58
```

Run `build/paintshop` without arguments to list every solver and its options. Each run prints one CSV row with the
instance, the solver and the solver's columns; `build/paintshop header <solver>` prints the matching header:

```
$ build/paintshop header beam
instance,solver,beta,guide,tr_weight,run_cap,tie_break,cost,valid,time,max_run
$ build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --beta 300
instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix,beam,300,frag,0.4,0,fill,26,1,0.13,13
```

`cost` is the number of color changes and `valid=1` means that the solution was replayed and its cost recomputed
independently. Every solver builds its solution within the measured time; LCBS, RH-DP and the A*
can also write it (every operation, including the forced greedy retrievals) with `--solution-out FILE`, after the
time is taken (the A* writes one only when it finds a solution cheaper than its upper bound; otherwise the bound is
optimal). Any solution file can be checked independently:

```bash
build/paintshop beam instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix --solution-out sol.csv
build/paintshop verify instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix sol.csv   # valid=1 cost=...
```

A solution file can also be drawn over time: when every car is stored, how it moves forward in its lane and when it
is painted (see the [visual guide](docs/visual_guide.md#3-what-a-good-schedule-looks-like)):

```bash
python scripts/utils/plot_solution.py instances/stappert2026/quadratic_buffer/instance_10_4_100_0.mix sol.csv -o sol.svg
```

New instances can be generated with the procedure of Stappert et al. For example, the 4×4 group with N = 1000 of
the scalability set (see [instances/scalability/SOURCE.md](instances/scalability/SOURCE.md)):

```bash
python scripts/utils/generate_instances.py --colors 10 --lanes 4 --capacity 4 --length 1000 --count 10 \
    --demand plain --seed 2 --out instances/scalability/quadratic_buffer
```

## Reproducing the results

### Tables, figures and numbers of the paper

The raw results of all the experiments are included in `experiments/` (one CSV file per experiment and instance set),
so the tables and figures of the paper can be regenerated directly from them:

```bash
python scripts/paper/make_paper.py --out build/paper
```

It writes the rows of every table of the paper and of its Supplementary Material (`tables/*.tex`), the curves of the
quality/time figure (`figures/data/*.dat`) and `numbers.txt`, with every other number quoted in the text, by section.
There is one module per section of the paper (`methodology.py`, `calibration.py`, `benchmark.py`, `quality_time.py`,
`scalability.py`, `ablation.py`, `flow.py`); the helpers that read the results are in `scripts/paper/utils.py`, and
the values published by Stappert et al. in `scripts/paper/paper_data.py`.

### Experiments

Each script in `scripts/experiments/` runs one experiment and writes its raw results to the experiments directory.
Existing result files are never overwritten unless `OVERWRITE=1` is set; to rerun an experiment without touching
the reported results, set another output directory:

```bash
EXPERIMENTS_DIR=/tmp/rerun JOBS=8 scripts/experiments/beam.sh ablation
```

The paths of the data are set in `settings.env`: `DATA_DIR` (by default, the repository), from which the instances
are read (`$DATA_DIR/instances/`), and `EXPERIMENTS_DIR` (by default, `$DATA_DIR/experiments`), where the results are
written. To keep the data elsewhere on a machine (e.g. a large disk), write the new values in `settings.local.env`,
which is not tracked by git:

```bash
echo "DATA_DIR=/path/to/data/PaintShop" > settings.local.env   # then copy instances/ there
```

| Script | Experiments |
|---|---|
| `beam_tuning.sh prelim\|tune` | Calibration of the beam search on the validation set (bound × weight w of the within-lane color changes × tie-break) |
| `beam.sh main\|other\|small\|ablation\|curve` | Selected beam search: widths 1k and 10k on the main and the other sets (timed), widths 1–100 (timed), ablation of the guide, quality/time curve |
| `epping.sh validation\|benchmark\|budget-fit\|curve` | RH-DP: selection of the configuration on the validation set, benchmark (timed), budgets matching the LCBS curve, quality/time curve |
| `greedy.sh` | Greedy heuristics of the paper on every set |
| `flow.sh` | Longest exclusive run and its cap (exact feasibility pruning, no parameter) |
| `exact.sh 2x2\|3x3` | A* on every 2×2 or 3×3 instance (3×3 needs more than 100 GB of memory for 15 colors) |
| `scalability.sh pilot\|lcbs\|rhdp` | LCBS (widths 1k and 10k) and RH-DP on the scalability set (N = 500 and 1000, timed): a pilot on one instance per group, then every instance |
| `solutions.sh lcbs\|rhdp` | Solution files (every operation) of LCBS (widths 1k and 10k) and RH-DP on the benchmark, in `experiments/solutions/` |
| `tie_break.sh` | Sensitivity of the benchmark results to the tie-break rule (not reported) |
| `run_all.sh select\|costs\|timed` | Calibration on the validation set, then the benchmark (except A* on 3×3) |

Jobs that fail (error, time or memory limit) are listed in `<output>.csv.failed`.

Times are CPU time of the process (`clock_gettime(CLOCK_PROCESS_CPUTIME_ID)`, see `src/utils/timer.hpp`); the solvers
are single-threaded. Experiments whose times are reported run with a timing protocol: one process at a time, pinned to one core, on an exclusive machine
(`TIMING=1`, see `scripts/experiments/run_jobs.sh`; `SHARD=k/n` splits such an experiment across machines and
`merge_shards.sh` joins the parts). The quality/time curves run 20 processes at a time, each pinned to its own core
(`PINNED=20`): their times are comparable with each other, not with the timed runs. The reported experiments were run on the nodes of a computing cluster
(2 × Intel Xeon Gold 6148, GCC 9.4).

All the solvers are deterministic: rerunning them gives the same costs.

LCBS orders the states of a level by score, then by the tie-break rule (by default `fill`: fewer cars in the buffer
first), then by the canonical key of the state; RH-DP orders its end states by its criterion, then by the key. These
are strict total orders, so the results do not depend on the standard library or on the order in which states are
generated (except with `--tie-break generation`, which uses that order by definition). `ctest --test-dir build` checks
that the build reproduces a sample of the stored results, and `python tests/invariance.py` that LCBS (with width 100
and the `random:1` tie-break) and RH-DP give the same cost when the lanes of an instance are renumbered. The experiment scripts need GNU tools (`timeout`, `nproc`,
`realpath`); on macOS install coreutils, on Windows use WSL.

See [experiments/README.md](experiments/README.md) for the provenance of each result file.

## Instances

The instances of Stappert et al. are distributed under the CC BY 4.0 license
([Mendeley Data, doi:10.17632/zbg64f6vb3.1](https://doi.org/10.17632/zbg64f6vb3.1)); see
[instances/stappert2026/SOURCE.md](instances/stappert2026/SOURCE.md).

## License

The code, the instances we generated and the results of this repository are licensed under the
[Creative Commons Attribution 4.0 International license (CC BY 4.0)](LICENSE). The material of third parties keeps
its own license and attribution: the instances of Stappert et al. in `instances/stappert2026/` and their published
results in `experiments/literature/lutz2025/`, both under CC BY 4.0 (see the `SOURCE.md` file of each folder).
