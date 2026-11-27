#!/usr/bin/env bash
# Large neighborhood search: the beam search (configuration $BEAM of common.sh) gives the start, and windows of
# consecutive decisions are rebuilt by a narrow beam search that must reach the same buffer state (src/solvers/lns.hpp).
#
# Usage: scripts/experiments/lns.sh prelim|final-beam|final
#   prelim (validation set): preliminary scan that sets the ranges of the calibration grid: one parameter at a time
#        around a center (windows of 20-60 decisions, repair width 100, repair guide "target", start width 1k: the
#        configuration of the first LNS experiments), on the 170 validation instances of the main set, 60 s, seed 1.
#        Two more configurations change the start (another bound of the guide; the tie-break "progress" instead of the
#        selected one) to check whether the LNS depends on the configuration of its start, and two change the weight of
#        the transitions in the repair guide (0.001, lexicographic, and 1; by default it is that of the start).
#        The configurations only need to be compared under the same conditions, so it runs PINNED processes
#        (default 20) per machine, each pinned to its own core (see run_jobs.sh).
#   final-beam, final (validation set): the experiment that decides whether the LNS is kept. In `prelim` no
#        configuration beat the selected beam search with width 10k, but a wider start was better (300 < 1k < 3k), so
#        the LNS is given its strongest start and compared with a wider beam search at the same time:
#        final-beam: the selected beam search with width 30k, seeds 1-5 (tie-break random:1-5), 170 instances of the
#        main set; final (after merging final-beam): the LNS that starts from the selected beam search with width 10k
#        (same seed) and the center configuration of `prelim` (windows of 20-60 decisions, repair width 100, guide
#        "target"), with the CPU time of the beam search with width 30k on the same instance and seed as its limit.
#        Both run PINNED, under the same conditions; the LNS is kept only if its total cost is lower.
# The time limit (CPU time) covers the whole run, including the initial beam search.
source "$(dirname "$0")/common.sh"
VALIDATION=instances/validation/quadratic_buffer

# lns <instance> <time limit> <start width> <window min> <window max> <repair width> <repair guide> [seed] [start]
lns() {
    echo "lns $1 --time-limit $2 --beta $3 ${9:-$BEAM} --window-min $4 --window-max $5 --repair-width $6" \
        "--repair-guide $7 --seed ${8:-1}"
}

case "${1:-}" in
prelim)
    # start width, window min, window max, repair width, repair guide
    CONFIGS=("1000 20 60 100 target" "1000 10 30 100 target" "1000 40 120 100 target" "1000 20 60 30 target"
             "1000 20 60 300 target" "1000 20 60 100 frag" "300 20 60 100 target" "3000 20 60 100 target")
    # Other starts: the other bound (lb, or frag if the selected one is lb), and the tie-break "progress".
    other=$([[ "$BEAM" == *"--guide lb "* ]] && echo frag || echo lb)
    START_BOUND=$(sed -E "s/--guide [a-z]+/--guide $other/" <<< "$BEAM")
    START_TIE=$(sed -E "s/--tie-break [^ ]+/--tie-break progress/" <<< "$BEAM")
    for f in $(instances "$VALIDATION"); do
        for c in "${CONFIGS[@]}"; do
            set -- $c
            lns "$f" 60 "$1" "$2" "$3" "$4" "$5" 1
        done
        lns "$f" 60 1000 20 60 100 target 1 "$START_BOUND"
        lns "$f" 60 1000 20 60 100 target 1 "$START_TIE"
        lns "$f" 60 1000 20 60 100 target 1 "$BEAM --repair-tr-weight 0.001"
        lns "$f" 60 1000 20 60 100 target 1 "$BEAM --repair-tr-weight 1"
    done | TIMING=0 PINNED="${PINNED:-20}" run lns/validation_prelim.csv
    ;;
final-beam)
    for f in $(instances "$VALIDATION"); do
        for s in 1 2 3 4 5; do echo "beam $f --beta 30000 ${BEAM/random:1/random:$s}"; done
    done | TIMING=0 PINNED="${PINNED:-20}" run lns/validation_final_beam30k.csv
    ;;
final)
    csv_select "$EXPERIMENTS_DIR"/lns/validation_final_beam30k.csv instance,time,tie_break |
        while read -r f t r; do lns "$f" "$t" 10000 20 60 100 target "${r#random:}" "${BEAM/random:1/$r}"; done |
        TIMING=0 PINNED="${PINNED:-20}" run lns/validation_final_lns.csv
    ;;
*) echo "usage: $0 prelim|final-beam|final" >&2; exit 2 ;;
esac
