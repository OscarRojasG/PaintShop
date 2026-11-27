#!/usr/bin/env bash
# Beam search with the configuration selected on the validation set ($BEAM of common.sh; beam_tuning.sh). Every
# experiment covers the four sets of the benchmark; reported results use seeds 1-5 (tie-break random:1-5).
#
# Usage: scripts/experiments/beam.sh main|other|small|ablation|curve|curve-other
#   main:     widths 1k and 10k on the main set, with the timing protocol (TIMING=1, one process per machine).
#   other:    the same on the other three sets (timing protocol).
#   small:    widths 1, 3, 10, 30 and 100 on the four sets (timing protocol): the smallest width, and time, that
#             reaches a target quality (e.g. the best of Stappert et al. or Epping's DP).
#   ablation: widths 1k and 10k on the four sets (costs only): each bound of the guide with its best configuration on
#             the validation set (none and lb, both with w = 0.4), and the selected bound without the weighted
#             transitions (w = 0, and w = 0.001, which only breaks ties; the value of the pilot).
#   curve:    quality/time curve of the selected configuration and of w = 0.001 (the configuration of the pilot):
#             widths 100 to 30k, seeds 1-5, main set. PINNED processes under the same conditions: the curves can be
#             compared with each other, but the times are not those of the timing protocol (about 8 % higher).
#   curve-other: the same curve on the other three sets, with seed 1 only (the most expensive experiment; on the main
#             set the seeds change the total by 0.1-0.3 %).
source "$(dirname "$0")/common.sh"

# beams <widths> <instances...>: one job per instance, width and seed, with the options of $BEAM (or $CONF).
beams() {
    local conf=${CONF:-$BEAM} widths=$1
    shift
    for f in $(instances "$@"); do
        for b in $widths; do
            for s in ${SEEDS:-1 2 3 4 5}; do echo "beam $f --beta $b ${conf/random:1/random:$s}"; done
        done
    done
}

# curve <seeds> <instances...>
curve() {
    local seeds=$1
    shift
    for w in 0.001 0.4; do
        CONF=$(sed -E "s/--tr-weight [^ ]+/--tr-weight $w/" <<< "$BEAM") SEEDS=$seeds \
            beams "100 300 1000 3000 10000 30000" "$@"
    done | shuf --random-source=<(yes)
}

case "${1:-}" in
main) beams "1000 10000" "$MAIN" | TIMING=1 run beam/beam_quadratic.csv ;;
other) beams "1000 10000" "${OTHER_SETS[@]}" | TIMING=1 run beam/beam_other_sets.csv ;;
small) beams "1 3 10 30 100" "$SETS" | TIMING=1 run beam/beam_small_widths.csv ;;
ablation)
    {
        CONF=$(sed -E 's/--guide [a-z]+/--guide none/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--guide [a-z]+/--guide lb/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0.001/' <<< "$BEAM") beams "1000 10000" "$SETS"
    } | run ablation/beam_ablation.csv
    ;;
curve) curve "1 2 3 4 5" "$MAIN" | TIMING=0 PINNED="${PINNED:-20}" run beam/quality_time_quadratic.csv ;;
curve-other) curve 1 "${OTHER_SETS[@]}" | TIMING=0 PINNED="${PINNED:-20}" run beam/quality_time_other_sets.csv ;;
*) echo "usage: $0 main|other|small|ablation|curve|curve-other" >&2; exit 2 ;;
esac
