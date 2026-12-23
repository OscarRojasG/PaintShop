# Visual guide

An illustrated tour of the problem, the methods and the code, to read alongside [formulation.md](formulation.md) and
the sources. In every figure a car is drawn as a square with the number of its color. The figures are generated from
the code and the stored results by `scripts/utils/guide_figures.py` (see
[Regenerating the figures](#regenerating-the-figures)).

## 1. The problem

![One moment of the process: the remaining input sequence, a buffer of three FIFO lanes of five cars, and the output
so far with three color changes. Arrow S stores the next car at the back of lane 0; arrow R sends the front car of
lane 2 to the paint shop.](figures/problem.svg)

Cars arrive in a fixed order (the input sequence) and pass through a buffer of FIFO lanes on their way to the paint
shop. At every step one of two operations takes place:

- **S** (store): the next car of the input enters the back of a lane that is not full;
- **R** (retrieve): the car at the front of a lane leaves for the paint shop.

The goal is an output with as few color changes as possible; the first car counts as one. Since the lanes are FIFO,
the output is a merge of the lane contents, limited at every moment by the capacities.

One rule simplifies the search: if the front car of a lane has the color of the last car painted, retrieving it is
optimal (Stappert et al.), and it costs nothing. The beam search, Epping's DP and the A* apply these **forced
retrievals** after every decision (`Simulator::greedy_retrieve` in `src/core/state.cpp`), so they only decide the
other operations.

## 2. A worked example

Six cars `1 2 1 2 1 2` and two lanes of two cars. Without a buffer the output would have 6 color changes; the beam
search finds this solution with 2 (every row is the state after one decision and the forced retrievals it triggers):

![The nine states of a solution of the small instance, one per row: the decision, the forced retrievals, the
remaining input, the two lanes, the output, and the counters u, cost and u + cost, which equals the row
number.](figures/worked_example.svg)

The 2s wait in lane 0 while the 1s pass through lane 1. The last column shows the property the beam search is built
on. A decision is either a store, which adds one to `u` (cars stored) and costs nothing, or a retrieval that changes
the color (the free ones were applied before), which adds one to the cost. So after `k` decisions **`u + cost = k`**,
and every state of a level of the search has the same `u + cost`. Two consequences in `src/solvers/beam_search.cpp`:

- duplicates within a level have the same cost, so the first one generated is kept;
- a complete state (`u = N`) costs `level - N`, so no complete state of a later level can cost less: the search stops
  at the first level that holds a complete state.

## 3. What a good schedule looks like

Instance `quadratic_buffer/instance_5_3_100_0.mix`: 100 cars, 5 colors, 3 lanes of 3 cars. Each block below is a run
of cars of one color, so the number of blocks is the number of color changes:

![The input sequence, with 80 color changes, and the outputs of Epping's DP, with 27, and of the beam search, with
24, the optimum proved by the A*.](figures/input_vs_output.svg)

The same beam search solution over time. Every column is one operation; the rows show the car stored, the content of
every lane (one row per slot) and the car painted. Cars of one color gather in a lane and leave together:

![The 200 operations of the solution: when each car is stored, how it moves forward in its lane, and when it is
painted, with a tick at each of the 24 color changes.](figures/buffer_timeline.svg)

Any solution written with `--solution-out` can be drawn this way, and the solution file is its table version (one row
per operation):

```bash
build/paintshop beam instances/stappert2026/quadratic_buffer/instance_5_3_100_0.mix --solution-out sol.csv
python scripts/utils/plot_solution.py instances/stappert2026/quadratic_buffer/instance_5_3_100_0.mix sol.csv -o sol.svg
```

## 4. The beam search (LCBS)

`BeamSearchSolver::search` in `src/solvers/beam_search.cpp` goes level by level; a level is one decision:

```mermaid
flowchart TD
    A["root: initial buffer,<br/>forced retrievals applied"] --> B{"is a state of the<br/>beam complete?"}
    B -- yes --> Z["rebuild its operations<br/>from the decision trace,<br/>replay and verify them"]
    B -- no --> C["expand every state:<br/>S: each lane with room<br/>R: each non-empty lane<br/>(one lane per class<br/>of identical lanes)"]
    C --> D["apply the forced retrievals"]
    D --> E["drop duplicates<br/>(same canonical key)"]
    E --> F["score every state:<br/>f = cost + h + 0.4 × tr"]
    F --> G["keep the β best; ties:<br/>fewer cars in the buffer,<br/>then the key"]
    G --> B
```

The order (score, then cars in the buffer, then the key) is a strict total order, so the result does not depend on the
standard library or on the order in which states are generated.

### The score

![A state of the search with its parts of the score marked: two separate blocks of color 1 in lane 0, and a triangle
under each pair of neighbors of different colors in a lane. Cost 7, h 5, tr 5, so f = 7 + 5 + 0.4 × 5 =
14.](figures/score.svg)

- **h, the fragmentation bound** (`src/core/bounds.hpp`). Two blocks of the same color in a FIFO lane, separated by
  another color, cannot leave in the same run. For every color, the largest number of its blocks in one lane is a lower
  bound on the runs of that color still to come; a color that only remains in the input adds one, unless it is the
  current color. In the figure:

  | Color | Blocks in lanes 0 / 1 / 2 | Adds to h |
  |---|---|---|
  | 1 | 2 / 0 / 1 | 2 |
  | 2 | 1 / 1 / 1 | 1 |
  | 3 | 0 / 1 / 1 | 1 |
  | 4 | only in the input, and it is the current color | 0 |
  | 5 | only in the input | 1 |
  | | **h** | **5** |

- **tr, the transitions inside the lanes** (`lane_transitions` in `src/core/bounds.cpp`): pairs of neighbors of
  different colors in a lane (▲). The output changes color at least once between the two cars of a pair, but lanes
  can share these changes, so `tr` is not a bound: it measures how mixed the buffer is. It is the part of the score
  that matters most ([section 7](#7-how-much-each-part-matters)).

### Lane symmetry

States that differ only by a permutation of lanes of equal capacity have the same future, so they are merged. The
canonical key (`State::canonical_key` in `src/core/state.cpp`) lists `u`, the current color and the lanes, each one as
`<capacity>:<colors>/` with the colors written as letters (`'A' + color`), in sorted order. With `u = 5`, current
color 2 and two lanes of two cars (front first):

```
state A   lane 0 = 1 2   lane 1 = 3     key 5|2|2:BC/2:D/
state B   lane 0 = 3     lane 1 = 1 2   key 5|2|2:BC/2:D/
```

## 5. Epping's rolling-horizon DP

![Six windows of the rolling horizon: each one plans the next six cars and executes the first
three.](figures/epping_windows.svg)

`src/solvers/epping.cpp` adapts the rolling-horizon DP of Epping (2004, ch. 8) to the fully flexible variant. In each
window it:

1. searches the sequences of operations that store the next 6 cars, with a 0-1 BFS that keeps the cheapest path to
   each canonical key and expands at most 50,000 states (`--window`, `--max-states`);
2. picks the end state with the lowest cost (`--select cost`, Epping's rule) or the lowest cost + h (`--select bound`,
   used in the benchmark);
3. executes the first half of the window (3 cars) and starts the next window from there.

100 cars take 33 windows; the last one plans and executes all the remaining cars.

## 6. The other solvers

- **`astar`** (`src/solvers/astar.cpp`): exact A* over the same states, with f = cost + h (the fragmentation bound
  never overestimates) and a bucket queue. It takes an upper bound `--ub`, such as the cost found by the beam search,
  and prunes every state with f ≥ ub: the first complete state it reaches is optimal, and if the search runs out, ub
  is optimal. Lanes must have equal capacity.
- **`greedy-paper`** (`src/solvers/greedy.cpp`): the two greedy heuristics of Stappert et al., as published. Both
  store in the first lane whose last car has the color of the incoming car (otherwise the least occupied lane) and
  retrieve greedily (otherwise from the first non-empty lane). The greedy retrieves one car when every lane holds a
  car and otherwise stores until the buffer is full; the fill-rate greedy alternates between storing and retrieving
  at two fill-rate thresholds, the best pair of a 101 × 101 grid for each instance.

## 7. How much each part matters

Mean color changes per instance over the 790 instances of the four sets, from the stored results, with the metric of
the paper: the mean of the 10 instances of each group, averaged over the 79 groups.

![Bar chart of the mean color changes per instance of each method: greedy 61.2, fill-rate greedy 49.2, Epping's DP
39.9, LCBS with width 1,000 31.9 and with width 10,000 30.8.](figures/methods.svg)

| Method | Mean color changes per instance | Mean CPU time per instance |
|---|---|---|
| Greedy (Stappert et al.) | 61.2 | not timed |
| Fill-rate greedy (Stappert et al.) | 49.2 | not timed |
| Epping's DP (bound, window 6, 50,000 states) | 39.9 | 12.1 s |
| LCBS, β = 1,000 | 31.9 | 1.2 s |
| LCBS, β = 10,000 | 30.8 | 13.9 s |

The times are those of the timed runs (one process at a time on a cluster node, see the README).

The ablation runs the beam search with parts of the score removed:

![Bar chart of the increase in total color changes when part of the score is removed, at width 1,000: cost only
+44.5 %, no transitions +23.5 %, transitions only to break ties +6.6 %, no bound +2.1 %, simpler bound +0.4
%.](figures/ablation.svg)

| Score at β = 1,000 | Total color changes |
|---|---|
| cost + h + 0.4 × tr (selected) | reference |
| distinct colors left instead of h (`--guide lb`) | +0.4 % |
| cost + 0.4 × tr, no bound (`--guide none`) | +2.1 % |
| cost + h + 0.001 × tr: transitions only break ties | +6.6 % |
| cost + h, no transitions (`--tr-weight 0`) | +23.5 % |
| cost only (`--guide none --tr-weight 0`) | +44.5 % |

## 8. Code map

How a run goes through the sources:

```mermaid
flowchart TD
    main["main.cpp<br/>command line"] --> factory["solvers/factory.cpp<br/>builds the solver<br/>from its options"]
    factory --> solvers
    subgraph solvers ["src/solvers (common interface: solver.hpp)"]
        greedy["greedy-paper<br/>greedy.cpp"]
        beam["beam (LCBS)<br/>beam_search.cpp"]
        epping["epping<br/>epping.cpp"]
        astar["astar<br/>astar.cpp"]
    end
    subgraph core ["src/core"]
        instance["instance.cpp<br/>.mix reader"]
        state["state.cpp<br/>State, Simulator,<br/>canonical key"]
        bounds["bounds.cpp<br/>fragmentation bound,<br/>transitions"]
        verify["solution.cpp, verify.cpp<br/>replay and checks"]
    end
    main --> instance
    greedy --> state & verify
    beam --> state & bounds & verify
    epping --> state & bounds & verify
    astar --> bounds
```

How the results are produced and used:

```mermaid
flowchart LR
    scripts["scripts/experiments/*.sh<br/>one script per experiment"] --> jobs["run_jobs.sh<br/>parallel or timed runs"]
    jobs --> bin["build/paintshop<br/>one CSV row per run"]
    bin --> csv["experiments/*/*.csv"]
    csv --> nb["scripts/paper/make_paper.py<br/>tables, figure data and<br/>numbers of the paper"]
    csv --> tests["tests/regression.py<br/>same results with<br/>the current build"]
    csv --> guide["scripts/utils/guide_figures.py<br/>charts of this guide"]
```

## Regenerating the figures

From the repository root, after building (see the README) and with the Python packages of `requirements.txt`:

```bash
python scripts/utils/guide_figures.py   # writes docs/figures/*.svg
```

The script solves the two example instances with `build/paintshop`, replays and checks the solutions, and reads the
charts' numbers from `experiments/` with the helpers of `scripts/paper/utils.py`; rerunning it rewrites the same files. The
colors of the cars are five hues that stay distinguishable in every pair, also under protanopia and deuteranopia,
and the number on each car identifies its color without relying on hue.
