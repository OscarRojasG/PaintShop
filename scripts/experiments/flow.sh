#!/usr/bin/env bash
# Flow continuity (secondary metric of Stappert et al., Sec. 6.6): longest exclusive run (only stores or only
# retrievals) of the solutions of the selected beam search ($BEAM), and the cost of capping it (--run-cap K). With a
# cap, states that can no longer be completed within it are pruned by an exact test (Simulator::viable), so there is
# no parameter to calibrate and the search never fails.
#
# Usage: scripts/experiments/flow.sh
#   No cap and caps K in {20, 10, 5}, widths 1k and 10k, seeds 1-5, on the main and initially filled sets of the
#   benchmark. Costs only.
source "$(dirname "$0")/common.sh"

for f in $(instances "$MAIN" "$SETS/initially_filled_buffer"); do
    for b in 1000 10000; do
        for s in 1 2 3 4 5; do
            for K in 0 20 10 5; do echo "beam $f --beta $b ${BEAM/random:1/random:$s} --run-cap $K"; done
        done
    done
done | run flow/beam_run_cap.csv
