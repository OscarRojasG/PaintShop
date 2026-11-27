#!/usr/bin/env bash
# Beam search with the configuration selected on the validation set ($BEAM of common.sh; beam_tuning.sh), widths 1k
# and 10k, seeds 1-5 (tie-break random:1-5).
#
# Usage: scripts/experiments/beam.sh main|other|ablation|curve
#   main:     main set, with the timing protocol (TIMING=1, one process per machine): reported costs and times.
#   other:    the other three sets (costs only, parallel).
#   ablation: main set (costs only): each bound of the guide with its best configuration on the validation set (none
#             and lb, both with w = 0.4 and the random tie-break), and the selected bound without the weighted
#             transitions (w = 0, and w = 0.001, which only breaks ties; the value of the pilot).
#   curve:    quality/time curve of the selected configuration and of w = 0.001 (the configuration of the pilot):
#             widths 100 to 30k, seeds 1-5, main set. PINNED processes under the same conditions: the curves can be
#             compared with each other, but the times are not those of the timing protocol (about 8 % higher).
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
curve)
    for f in $(instances "$MAIN"); do
        for w in 0.001 0.4; do
            conf=$(sed -E "s/--tr-weight [^ ]+/--tr-weight $w/" <<< "$BEAM")
            for b in 100 300 1000 3000 10000 30000; do
                for s in 1 2 3 4 5; do echo "beam $f --beta $b ${conf/random:1/random:$s}"; done
            done
        done
    done | shuf --random-source=<(yes) | TIMING=0 PINNED="${PINNED:-20}" run beam/quality_time_quadratic.csv
    ;;
*) echo "usage: $0 main|other|ablation|curve" >&2; exit 2 ;;
esac
