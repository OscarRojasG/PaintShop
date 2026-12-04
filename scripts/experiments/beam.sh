#!/usr/bin/env bash
# Beam search with the configuration selected on the validation set ($BEAM of common.sh; beam_tuning.sh). Every
# experiment covers the four sets of the benchmark. With a random tie-break, each run is repeated with seeds 1-5
# (random:1-5); with a deterministic one (the current selection, fill), once.
#
# The modes below write the files *_full.csv (full lane symmetry, calibration tune-full). The files without the
# suffix are the runs up to experiments-v9 (local symmetry, random tie-break, seeds 1-5), described as they were:
#
# Modes up to experiments-v9: main|other|small|ablation|curve|curve-other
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
#
# Usage (current): scripts/experiments/beam.sh main|other|small|main-small|ablation|curve
#   main, other, small: as above, one run per instance (files *_v11.csv; *_full.csv: the same with experiments-v10, slower code); main-small runs main, then small.
#   ablation: as above (none and lb with their best configuration of tune-full, w = 0.4 and fill), plus the guide
#             without bound and without transitions (none, w = 0).
#   curve:    as above, on the four sets with one run per instance, in one file.
source "$(dirname "$0")/common.sh"

# beams <widths> <instances...>: one job per instance, width and seed, with the options of $BEAM (or $CONF).
beams() {
    local conf=${CONF:-$BEAM} widths=$1
    shift
    for f in $(instances "$@"); do
        for b in $widths; do
            if [[ $conf == *random:1* ]]; then
                for s in ${SEEDS:-1 2 3 4 5}; do echo "beam $f --beta $b ${conf/random:1/random:$s}"; done
            else
                echo "beam $f --beta $b $conf"
            fi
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
main) beams "1000 10000" "$MAIN" | TIMING=1 run beam/beam_quadratic_v11.csv ;;
other) beams "1000 10000" "${OTHER_SETS[@]}" | TIMING=1 run beam/beam_other_sets_v11.csv ;;
small) beams "1 3 10 30 100" "$SETS" | TIMING=1 run beam/beam_small_widths_v11.csv ;;
main-small)  # main, then small, in one job (both with the timing protocol). Broken in experiments-v10 (relative $0
    # after the cd of common.sh); fixed afterwards, not used by the reported runs (main and small ran separately).
    "$ROOT/scripts/experiments/beam.sh" main
    "$ROOT/scripts/experiments/beam.sh" small
    ;;
ablation)
    # Each bound with its best configuration on validation (tune-full: w = 0.4, fill for none and lb), the selected
    # bound without the weighted transitions (w = 0; w = 0.001, which only breaks ties), and the guide without bound
    # and without transitions (none, w = 0).
    {
        CONF=$(sed -E 's/--guide [a-z]+/--guide none/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--guide [a-z]+/--guide lb/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--tr-weight [^ ]+/--tr-weight 0.001/' <<< "$BEAM") beams "1000 10000" "$SETS"
        CONF=$(sed -E 's/--guide [a-z]+/--guide none/; s/--tr-weight [^ ]+/--tr-weight 0/' <<< "$BEAM") \
            beams "1000 10000" "$SETS"
    } | run ablation/beam_ablation_v11.csv
    ;;
curve)  # the four sets, one run per instance (deterministic tie-break)
    curve 1 "$MAIN" "${OTHER_SETS[@]}" | TIMING=0 PINNED="${PINNED:-20}" run beam/quality_time_all_sets_v11.csv ;;
*) echo "usage: $0 main|other|small|main-small|ablation|curve" >&2; exit 2 ;;
esac
