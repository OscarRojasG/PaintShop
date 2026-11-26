#!/usr/bin/env bash
# Hybrid (discarded): beam search with width 1k, then SA for 55 s starting from its lane assignment.
#
# Usage: scripts/experiments/hybrid.sh tune|run
#   tune (validation set): 5 configurations (t0, decoder width) on one validation instance per group of the main set
#        (17 instances). Rule fixed before running: the lowest total cost (scripts/analysis/selection.py).
#   run  (benchmark, configuration below): main set.
source "$(dirname "$0")/common.sh"

# Configuration selected on the validation set (experiments/tables/selection.txt).
T0=0.1
WIDTH=30

ASG="$(mktemp -d)"
trap 'rm -rf "$ASG"' EXIT
# Lane assignments of the beam search (written by the beam solver; not results by themselves).
assignments() {
    for f in "$@"; do
        echo "beam $f --beta 1000 --guide fragtr --assignment-out $ASG/$(echo "$f" | tr / _).txt"
    done | OVERWRITE=1 EXPERIMENTS_DIR="$ASG" run beam_assignments.csv
}
hyb() {
    echo "sa $1 --time-limit 55 --decoder-width $2 --final-width 5000 --t0 $3 --tf 0.01 --seed 1" \
         "--init-assignment $ASG/$(echo "$1" | tr / _).txt"
}

case "${1:-}" in
tune)
    FILES=$(instances instances/validation/quadratic_buffer | grep "_100_0.mix")
    assignments $FILES
    for f in $FILES; do
        for c in "0.1 10" "0.3 10" "0.5 10" "0.1 30" "0.3 30"; do set -- $c; hyb "$f" "$2" "$1"; done
    done | TIMING=1 run hybrid/validation_tuning.csv
    ;;
run)
    assignments $(instances "$MAIN")
    for f in $(instances "$MAIN"); do hyb "$f" $WIDTH $T0; done | TIMING=1 run hybrid/hybrid_60s.csv
    ;;
*) echo "usage: $0 tune|run" >&2; exit 2 ;;
esac
