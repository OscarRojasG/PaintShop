#!/usr/bin/env bash
# Flow continuity: longest exclusive run of the beam search solutions, and the cost of capping it (K = 20, 10, 5).
source "$(dirname "$0")/common.sh"
FILLED="$SETS/initially_filled_buffer"

instances "$FILLED" "$MAIN" | sed 's/^/beam /; s/$/ --beta 1000 --guide lbtr/' | run flow/beam_lbtr_b1000.csv

for f in $(instances "$MAIN" "$FILLED"); do
    for K in 0 20 10 5; do echo "beam $f --beta 1000 --guide lbtr --run-cap $K"; done
done | run flow/beam_lbtr_b1000_run_cap.csv
