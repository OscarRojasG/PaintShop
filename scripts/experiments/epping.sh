#!/usr/bin/env bash
# Rolling-horizon DP adapted from Epping (2004): both end-state rules, windows 4, 6 and 8, 50000 states per window.
#
# Usage: scripts/experiments/epping.sh validation|benchmark
#   validation: the 6 configurations on the main set of the validation set. Rule fixed before running: the
#               configuration with the lowest total cost is the one reported (scripts/analysis/selection.py).
#   benchmark:  the 6 configurations on the main set of the benchmark (the selected one is reported; the best of
#               the 6 per instance is reported as an oracle), with the timing protocol (TIMING=1, see run_jobs.sh).
source "$(dirname "$0")/common.sh"
case "${1:-}" in
    validation) SET=instances/validation/quadratic_buffer; OUT=epping/validation_epping_quadratic.csv ;;
    benchmark) SET=$MAIN; OUT=epping/epping_quadratic.csv; export TIMING=1 ;;  # reported times
    *) echo "usage: $0 validation|benchmark" >&2; exit 2 ;;
esac

for f in $(instances "$SET"); do
    for sel in cost bound; do
        for w in 4 6 8; do echo "epping $f --select $sel --window $w --max-states 50000"; done
    done
done | TIMEOUT=30m run "$OUT"
