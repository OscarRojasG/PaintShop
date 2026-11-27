#!/usr/bin/env bash
# Flow continuity: longest exclusive run (only stores or only retrievals) of the beam search solutions, and the cost of
# capping it (--run-cap K). With a cap, the guide adds penalty x excess, where excess is the occupancy that can no
# longer drop to K before the input is exhausted (--cap-penalty).
#
# Usage: scripts/experiments/flow.sh prelim|benchmark
#   prelim (validation set): preliminary scan that sets the range and spacing of the calibration of the penalty: the
#          selected beam search ($BEAM), width 1k, seed 1, caps K in {20, 10, 5}, penalty in {0, 0.1, 0.3, 1, 3, 10}
#          (0: the cap is only a constraint), on the main and initially filled sets of the validation set.
#   benchmark: the selected beam search without a cap and with caps K in {20, 10, 5} (penalty $PENALTY, selected on the
#          validation set), widths 1k and 10k, seeds 1-5, on the main and initially filled sets. Costs only.
source "$(dirname "$0")/common.sh"
PENALTY=0.5  # placeholder until the calibration on the validation set

case "${1:-}" in
prelim)
    V=instances/validation
    for f in $(instances "$V/quadratic_buffer" "$V/initially_filled_buffer"); do
        for K in 20 10 5; do
            for p in 0 0.1 0.3 1 3 10; do echo "beam $f --beta 1000 $BEAM --run-cap $K --cap-penalty $p"; done
        done
    done | run flow/validation_prelim.csv
    ;;
benchmark)
    for f in $(instances "$MAIN" "$SETS/initially_filled_buffer"); do
        for b in 1000 10000; do
            for s in 1 2 3 4 5; do
                for K in 0 20 10 5; do echo "beam $f --beta $b ${BEAM/random:1/random:$s} --run-cap $K --cap-penalty $PENALTY"; done
            done
        done
    done | run flow/beam_run_cap.csv
    ;;
*) echo "usage: $0 prelim|benchmark" >&2; exit 2 ;;
esac
