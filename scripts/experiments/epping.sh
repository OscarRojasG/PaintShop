#!/usr/bin/env bash
# Rolling-horizon DP adapted from Epping (2004), with full lane symmetry.
#
# Usage: scripts/experiments/epping.sh validation|benchmark|budget-fit|curve
#   validation: end-state rule (cost, bound) x window (4, 6, 8), M = 50000 states per window, on the four validation
#               sets. Selection: lowest total cost (notebooks/validation.ipynb): (bound, 6).
#   benchmark:  the selected configuration on the four sets of the benchmark, with the timing protocol (TIMING=1).
#   budget-fit: time vs M (500 to 300k) of the selected configuration on the 170 validation instances of the main set,
#               PINNED like the curve of the beam search, to choose the budgets of the curve.
#   curve:      quality/time curve on the four sets: the six values of M (EPPING_M) whose mean time on the main set
#               matches the widths 100 to 30k of the beam search curve (beam.sh curve), interpolated in log-log scale
#               from budget-fit and rounded. PINNED processes, like the beam search curve.
source "$(dirname "$0")/common.sh"
EPPING="--symmetry full"
SELECTED="--select bound --window 6"
EPPING_M=${EPPING_M:-580 1700 5400 16000 57000 180000}

case "${1:-}" in
validation)
    for f in $(instances instances/validation); do
        for sel in cost bound; do
            for w in 4 6 8; do echo "epping $f --select $sel --window $w --max-states 50000 $EPPING"; done
        done
    done | TIMEOUT=30m run epping/validation_epping_all_sets_full_canon.csv
    ;;
benchmark)
    for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
        echo "epping $f $SELECTED --max-states 50000 $EPPING"
    done | TIMING=1 TIMEOUT=30m run epping/epping_benchmark_v11.csv
    ;;
budget-fit)
    for f in $(instances instances/validation/quadratic_buffer); do
        for m in 500 1500 5000 15000 50000 150000 300000; do echo "epping $f $SELECTED --max-states $m $EPPING"; done
    done | TIMING=0 PINNED="${PINNED:-20}" TIMEOUT=30m run epping/validation_budget_fit_v11.csv
    ;;
curve)
    for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
        for m in $EPPING_M; do echo "epping $f $SELECTED --max-states $m $EPPING"; done
    done | TIMING=0 PINNED="${PINNED:-20}" TIMEOUT=30m run epping/quality_time_all_sets_v11.csv
    ;;
*) echo "usage: $0 validation|benchmark|budget-fit|curve" >&2; exit 2 ;;
esac
