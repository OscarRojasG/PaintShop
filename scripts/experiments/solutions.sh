#!/usr/bin/env bash
# Solution files (every operation, see src/core/solution.hpp) of the reported results, for independent verification.
# The runs are not timed (the reported times come from the timed runs of beam.sh and epping.sh); since both methods
# are deterministic, each run must give the cost of the reported result (checked by scripts/utils/solutions_index.py,
# which also builds solutions/optimal/ and solutions/index.csv). The solutions of the A* are written by its timed run
# (exact.sh).
#
# Usage: scripts/experiments/solutions.sh lcbs|rhdp
#   lcbs:  beam search with the selected configuration ($BEAM), widths 1k and 10k, four sets of the benchmark.
#   rhdp:  Epping's DP with the selected configuration (epping.sh), M = 50000, four sets.
#
# Solution of instances/stappert2026/<path>.mix: $EXPERIMENTS_DIR/solutions/<method>/<path>.csv.
source "$(dirname "$0")/common.sh"
SOL="$EXPERIMENTS_DIR/solutions"
EPPING=$(sed -n 's/^SELECTED="\(.*\)"$/\1/p' "$ROOT/scripts/experiments/epping.sh")

# out <method> <instance>: path of the solution file (its folder is created).
out() {
    local p="$SOL/$1/${2#"$SETS"/}"
    mkdir -p "$(dirname "$p")"
    echo "${p%.mix}.csv"
}

case "${1:-}" in
lcbs)
    for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
        echo "beam $f --beta 1000 $BEAM --solution-out $(out lcbs_1k "$f")"
        echo "beam $f --beta 10000 $BEAM --solution-out $(out lcbs_10k "$f")"
    done | run solutions/lcbs_runs.csv
    ;;
rhdp)
    for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
        echo "epping $f $EPPING --max-states 50000 --solution-out $(out rhdp "$f")"
    done | run solutions/rhdp_runs.csv
    ;;
*) echo "usage: $0 lcbs|rhdp" >&2; exit 2 ;;
esac
