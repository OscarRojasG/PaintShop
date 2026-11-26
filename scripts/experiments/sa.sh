#!/usr/bin/env bash
# Simulated annealing over lane assignments.
#
# Usage: scripts/experiments/sa.sh prelim|tune|run
#   prelim (validation set): preliminary scan that sets the ranges of the grid of `tune`: one parameter at a time
#        around a center (t0 0.2, tf 0.005, decoder width 3, final width 5000, the best values of an earlier grid),
#        on the 170 validation instances of the main set, 60 s, seed 1.
#   tune (validation set): grid t0 x tf x decoder width (5 x 5 x 5 values without tf >= t0: 115 configurations; the
#        ranges and spacing come from `prelim`) on the 170 validation instances of the main set, 60 s, seed 1 (one
#        run per instance on many instances rather than several seeds on a few: for a fixed number of runs it
#        estimates the expected cost best; Birattari, 2004). Selection
#        (scripts/analysis/selection.py): the configuration with the lowest total cost; it becomes the configuration
#        below. If the best value of a parameter falls on the edge of its range, the range is extended by one value
#        in that direction until it is inside.
#        The configurations only need to be compared under the same conditions, so the calibration runs PINNED
#        processes (default 20) per machine, each pinned to its own core (see run_jobs.sh).
#        The final width is fixed at 1000, not calibrated: in `prelim` it gave the same total cost as 5000 (and the
#        final decoding never improved on the cost found by the search), while 20000 was worse (it takes search time).
#   run  (benchmark, configuration below): 60 s on the main set, and time-matched runs (on each instance, the CPU time
#        of the beam search with width 10k), both with seeds 1-5 and the timing protocol (TIMING=1, one process per
#        machine).
# The time limit covers the whole run of the SA (including the final decoding). It is CPU time, so the results depend
# on the speed of the machine.
source "$(dirname "$0")/common.sh"
export TIMING=1

# Configuration selected on the validation set (experiments/tables/selection.txt).
T0=0.5
TF=0.01
WIDTH=10
FINAL=1000

# sa <instance> <time limit> <decoder width> <t0> <tf> [seed] [final width]
sa() { echo "sa $1 --time-limit $2 --decoder-width $3 --final-width ${7:-$FINAL} --t0 $4 --tf $5 --seed ${6:-1}"; }
VALIDATION=instances/validation/quadratic_buffer

case "${1:-}" in
prelim)
    # t0 tf width final
    CONFIGS=("0.2 0.005 3 5000" "0.1 0.005 3 5000" "0.5 0.005 3 5000" "0.2 0.002 3 5000" "0.2 0.01 3 5000"
             "0.2 0.005 1 5000" "0.2 0.005 2 5000" "0.2 0.005 5 5000" "0.2 0.005 3 1000" "0.2 0.005 3 20000")
    for f in $(instances "$VALIDATION"); do
        for c in "${CONFIGS[@]}"; do
            set -- $c
            sa "$f" 60 "$3" "$1" "$2" 1 "$4"
        done
    done | TIMING=0 PINNED="${PINNED:-20}" run sa/validation_prelim.csv
    ;;
tune)
    for f in $(instances "$VALIDATION"); do
        for t0 in 0.05 0.1 0.2 0.3 0.5; do
            for tf in 0.001 0.003 0.01 0.03 0.1; do
                awk -v a="$tf" -v b="$t0" 'BEGIN {exit !(a < b)}' || continue
                for w in 1 2 3 5 10; do sa "$f" 60 "$w" "$t0" "$tf" 1; done
            done
        done
    done | TIMING=0 PINNED="${PINNED:-20}" run sa/validation_tuning.csv
    ;;
run)
    for f in $(instances "$MAIN"); do
        for s in 1 2 3 4 5; do sa "$f" 60 $WIDTH $T0 $TF "$s"; done
    done | run sa/sa_60s.csv
    csv_select "$EXPERIMENTS_DIR"/beam_fragtr/beam_fragtr_quadratic.csv instance,time beta=10000 |
        while read -r f t; do
            for s in 1 2 3 4 5; do sa "$f" "$t" $WIDTH $T0 $TF "$s"; done
        done | run sa/sa_time_matched.csv
    ;;
*) echo "usage: $0 prelim|tune|run" >&2; exit 2 ;;
esac
