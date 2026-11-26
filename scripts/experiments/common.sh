#!/usr/bin/env bash
# Shared definitions for the experiment scripts (sourced, not executed).
#
# Every experiment writes its raw result lines to $OUT_DIR/<experiment>/<file>.txt. OUT_DIR defaults to
# experiments/, which already holds the reported results: run_jobs.sh refuses to overwrite them unless OVERWRITE=1.
# To reproduce an experiment without touching them, use e.g. OUT_DIR=/tmp/rerun.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
OUT_DIR="${OUT_DIR:-experiments}"
SETS=instances/stappert2026
MAIN="$SETS/quadratic_buffer"
OTHER_SETS=("$SETS/initially_filled_buffer" "$SETS/rectangular_buffer" "$SETS/imbalanced_color_distributions")

# Instances of a folder (recursive), sorted.
instances() { find "$@" -name "*.mix" | sort; }

# run <output file relative to OUT_DIR>: reads job lines from stdin and runs them.
run() {
    local jobs
    jobs="$(mktemp)"
    cat > "$jobs"
    "$ROOT/scripts/experiments/run_jobs.sh" "$jobs" "$OUT_DIR/$1"
    rm -f "$jobs"
}

# Cost of the result line of an instance in a result file (first match), e.g. to use as an upper bound.
cost_of() {  # cost_of <file> <instance> <filter regex>
    grep -h "^$2 .*$3" "$1" | head -1 | sed -E 's/.* cost=([0-9]+).*/\1/'
}
