#!/usr/bin/env bash
# Best cost reachable with each restricted lane-assignment decoder (A*), on the 2x2 instances of the main set.
# The upper bound (beam cost + 40) only limits the search; the result is the best cost reachable with the decoder.
source "$(dirname "$0")/common.sh"

for d in A B C; do
    for f in $(instances "$MAIN" | grep "_2_100_"); do
        ub=$(csv_select "$EXPERIMENTS_DIR"/beam/beam_quadratic.csv cost "instance=$f" beta=10000 tie_break=random:1)
        echo "astar $f --ub $((ub + 40)) --max-states-millions 50 --decoder $d"
    done | TIMEOUT=2m run "decoder_completeness/astar_decoder_${d}_2x2.csv"
done
