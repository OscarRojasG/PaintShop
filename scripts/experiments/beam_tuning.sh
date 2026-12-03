#!/usr/bin/env bash
# Calibration of the beam search on the validation set: bound of the guide (none, distinct remaining colors, or
# fragmentation), weight w of the transitions inside the lanes (--tr-weight) and tie-break rule.
#
# The modes above ran with local lane symmetry (up to experiments-v6). Since full lane symmetry became the standard
# (experiments-v7; see docs/research_log.md), the calibration is repeated from scratch with it, width 1k only:
#   prelim-full: the preliminary scan of `prelim`, with --symmetry full.
#   tune-full:   the grid bound x w x tie-break with the union of the weights of `tune` and `tune-ext`, width 1k, on the
#                790 validation instances, with --symmetry full. Selection: lowest total cost (notebooks/
#                validation.ipynb); if the best w is at an edge of the range, the range is extended in a further run.
#
# Usage: scripts/experiments/beam_tuning.sh prelim|tune|tune-ext|tune-10k-other|prelim-full|tune-full
#   prelim: preliminary scan that sets the range of w for the grid of the calibration: the three bounds with
#           w in {0, 1e-4, 1e-3, 1e-2, 1e-1, 1}, width 1k, tie-break random:1, on the 170 validation instances of the
#           main set. Every w from 1e-4 to 0.1 gave the same result: costs and bounds are integers and there are at
#           most 100 transitions, so a w below 0.01 only breaks ties between equal cost + bound (lexicographic order).
#   tune:   grid bound (none, lb, frag) x w (0; 0.001, lexicographic; 0.1, 0.3, 1, weighted) x tie-break rule (five
#           deterministic rules and random:1-5; the random rule counts as one, with the mean over its seeds), with
#           width 1k on the 790 validation instances (four sets) and width 10k on the 170 of the main set.
#           Selection (notebooks/validation.ipynb): the configuration with the lowest total cost over both widths
#           becomes the proposed method; the best configuration of each bound is used by the ablation of the guide.
#   tune-ext: the same grid with w in {0.15, 0.2, 0.4, 0.5, 0.7}: in `tune` the best w (0.3) was inside the range
#           but its neighbors were far worse (+5 % at 0.1, +9 % at 1), so the range was refined around it. The
#           selection uses both parts. Result: frag, w = 0.4, random (inside the range; neighbors +0.8 % at 0.3 and
#           +0.6 % at 0.5; w = 0.4 is also the best w of every bound, at both widths).
#   tune-10k-other: the whole grid (both weight ranges) with width 10k on the other three validation sets, run after
#           the selection as a check, so that both widths cover the four sets. Rule fixed before running: if the
#           selection over all the runs is the same configuration, the complete grid is reported; otherwise the
#           selection is not changed.
# Costs only (no times are reported), so the runs are parallel. The result files of tune and tune-ext also hold a
# seventh tie-break rule, cost-low, removed afterwards: it is identical to progress (see the comparator in
# src/solvers/beam_search.cpp) and the notebooks leave it out.
source "$(dirname "$0")/common.sh"
VALIDATION=instances/validation

case "${1:-}" in
prelim | prelim-full)
    SYM=$([[ $1 == prelim ]] && echo "local" || echo "full")
    OUT=$([[ $1 == prelim ]] && echo validation_prelim.csv || echo validation_full_prelim.csv)
    for f in $(instances "$VALIDATION/quadratic_buffer"); do
        for g in none lb frag; do
            for w in 0 0.0001 0.001 0.01 0.1 1; do
                echo "beam $f --beta 1000 --guide $g --tr-weight $w --tie-break random:1 --symmetry $SYM"
            done
        done
    done | run "beam_tuning/$OUT"
    ;;
tune-full)
    RULES=(progress key generation fill cost-high random:1 random:2 random:3 random:4 random:5)
    for f in $(instances "$VALIDATION"); do
        for g in none lb frag; do
            for w in 0 0.001 0.1 0.15 0.2 0.3 0.4 0.5 0.7 1; do
                for t in "${RULES[@]}"; do
                    echo "beam $f --beta 1000 --guide $g --tr-weight $w --tie-break $t --symmetry full"
                done
            done
        done
    done | run beam_tuning/validation_full_b1000.csv
    ;;
tune | tune-ext | tune-10k-other)
    WEIGHTS=$([[ $1 == tune ]] && echo "0 0.001 0.1 0.3 1" || echo "0.15 0.2 0.4 0.5 0.7")
    [[ $1 == tune-10k-other ]] && WEIGHTS="0 0.001 0.1 0.15 0.2 0.3 0.4 0.5 0.7 1"
    SUFFIX=$([[ $1 == tune ]] && echo "" || echo "_ext")
    RULES=(progress key generation fill cost-high random:1 random:2 random:3 random:4 random:5)
    grid() {  # grid <width> <instances...>
        local b=$1
        shift
        for f in $(instances "$@"); do
            for g in none lb frag; do
                for w in $WEIGHTS; do
                    for t in "${RULES[@]}"; do
                        echo "beam $f --beta $b --guide $g --tr-weight $w --tie-break $t --symmetry local"
                    done
                done
            done
        done
    }
    if [[ $1 == tune-10k-other ]]; then
        grid 10000 "$VALIDATION/initially_filled_buffer" "$VALIDATION/imbalanced_color_distributions" \
            "$VALIDATION/rectangular_buffer" | run beam_tuning/validation_b10000_other_sets.csv
        exit 0
    fi
    grid 1000 "$VALIDATION" | run "beam_tuning/validation_b1000_all_sets$SUFFIX.csv"
    grid 10000 "$VALIDATION/quadratic_buffer" | run "beam_tuning/validation_b10000_quadratic$SUFFIX.csv"
    ;;
*) echo "usage: $0 prelim|tune|tune-ext|tune-10k-other|prelim-full|tune-full" >&2; exit 2 ;;
esac
