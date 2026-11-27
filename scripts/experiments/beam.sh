#!/usr/bin/env bash
# Beam search with the configuration selected on the validation set ($BEAM of common.sh; beam_tuning.sh), widths 1k
# and 10k, seeds 1-5 (tie-break random:1-5).
#
# Usage: scripts/experiments/beam.sh main|other|ablation
#   main:     main set, with the timing protocol (TIMING=1, one process per machine): reported costs and times.
#   other:    the other three sets (costs only, parallel).
#   ablation: main set (costs only): each bound of the guide with its best configuration on the validation set (none
#             and lb, both with w = 0.4 and the random tie-break), and the selected bound without the weighted
#             transitions (w = 0, and w = 0.001, which only breaks ties; the value of the pilot).
source "$(dirname "$0")/common.sh"

# beams <instances...>: one job per instance, width and seed, with the options of $BEAM (or $CONF).
beams() {
    local conf=${CONF:-$BEAM}
    for f in $(instances "$@"); do
        for b in 1000 10000; do
            for s in 1 2 3 4 5; do echo "beam $f --beta $b ${conf/random:1/random:$s}"; done
        done
    done
}

case "${1:-}" in
main) beams "$MAIN" | TIMING=1 run beam/beam_quadratic.csv ;;
other) beams "${OTHER_SETS[@]}" | run beam/beam_other_sets.csv ;;
ablation)
    {
        CONF=$(sed -E 's/--guide [a-z]+/--guide none/' <<< "$BEAM") beams "$MAIN"
        CONF=$(sed -E 's/--guide [a-z]+/--guide lb/' <<< "$BEAM") beams "$MAIN"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0/' <<< "$BEAM") beams "$MAIN"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0.001/' <<< "$BEAM") beams "$MAIN"
    } | run ablation/beam_ablation_quadratic.csv
    ;;
*) echo "usage: $0 main|other|ablation" >&2; exit 2 ;;
esac
