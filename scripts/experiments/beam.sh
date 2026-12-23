#!/usr/bin/env bash
# Beam search with the configuration selected on the validation set ($BEAM of common.sh), on the four sets of the
# benchmark, one run per instance.
#
# Usage: scripts/experiments/beam.sh main|other|small|ablation|curve
#   main:     widths 1k and 10k on the main set, with the timing protocol (TIMING=1, one process per machine).
#   other:    the same on the other three sets.
#   small:    widths 1, 3, 10, 30 and 100 on the four sets (timing protocol).
#   ablation: widths 1k and 10k (costs only): each other bound of the guide with its best configuration on the
#             validation set (none and lb, w = 0.4), the selected bound without the weighted within-lane color changes (w = 0, and
#             w = 0.001, which only breaks ties), and the guide without bound and without within-lane changes (none, w = 0).
#   curve:    quality/time curve of the selected configuration and of w = 0.001, widths 100 to 30k. PINNED processes
#             under the same conditions: the times can be compared with each other and with the curve of RH-DP
#             (epping.sh curve), but they are not those of the timing protocol.
source "$(dirname "$0")/common.sh"

# beams <widths> <instances...>: one job per instance and width, with the options of $BEAM (or $CONF).
beams() {
    local conf=${CONF:-$BEAM} widths=$1
    shift
    for f in $(instances "$@"); do
        for b in $widths; do echo "beam $f --beta $b $conf"; done
    done
}
# conf <sed expression>: $BEAM with some options replaced.
conf() { sed -E "$1" <<< "$BEAM"; }

case "${1:-}" in
main) beams "1000 10000" "$MAIN" | TIMING=1 run beam/beam_quadratic.csv ;;
other) beams "1000 10000" "${OTHER_SETS[@]}" | TIMING=1 run beam/beam_other_sets.csv ;;
small) beams "1 3 10 30 100" "$SETS" | TIMING=1 run beam/beam_small_widths.csv ;;
ablation)
    {
        CONF=$(conf 's/--guide [a-z]+/--guide none/') beams "1000 10000" "$SETS"
        CONF=$(conf 's/--guide [a-z]+/--guide lb/') beams "1000 10000" "$SETS"
        CONF=$(conf 's/--tr-weight [^ ]+/--tr-weight 0/') beams "1000 10000" "$SETS"
        CONF=$(conf 's/--tr-weight [^ ]+/--tr-weight 0.001/') beams "1000 10000" "$SETS"
        CONF=$(conf 's/--guide [a-z]+/--guide none/; s/--tr-weight [^ ]+/--tr-weight 0/') beams "1000 10000" "$SETS"
    } | run ablation/beam_ablation.csv
    ;;
curve)
    for w in 0.001 0.4; do
        CONF=$(conf "s/--tr-weight [^ ]+/--tr-weight $w/") beams "100 300 1000 3000 10000 30000" "$MAIN" "${OTHER_SETS[@]}"
    done | shuf --random-source=<(yes) | TIMING=0 PINNED="${PINNED:-20}" run beam/quality_time_all_sets.csv
    ;;
*) echo "usage: $0 main|other|small|ablation|curve" >&2; exit 2 ;;
esac
