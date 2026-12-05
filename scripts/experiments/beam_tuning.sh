#!/usr/bin/env bash
# Calibration of the beam search on the validation set: bound of the guide (none, distinct remaining colors, or
# fragmentation), weight w of the transitions inside the lanes (--tr-weight) and tie-break rule, width 1k, full lane
# symmetry. Costs only, so the runs are parallel.
#
# Usage: scripts/experiments/beam_tuning.sh prelim|tune
#   prelim: preliminary scan that sets the range of w of the grid: the three bounds with w in {0, 1e-4, 1e-3, 1e-2,
#           1e-1, 1}, tie-break random:1, on the 170 validation instances of the main set.
#   tune:   grid bound (none, lb, frag) x w (0, 0.001, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.7, 1) x tie-break (five
#           deterministic rules and random:1-5, which counts as one rule with the mean over its seeds) on the 790
#           validation instances. Selection (notebooks/validation.ipynb): the configuration with the lowest total
#           cost is the proposed method ($BEAM of common.sh); the best configuration of each bound is used by the
#           ablation of the guide (beam.sh ablation).
source "$(dirname "$0")/common.sh"
VALIDATION=instances/validation

case "${1:-}" in
prelim)
    for f in $(instances "$VALIDATION/quadratic_buffer"); do
        for g in none lb frag; do
            for w in 0 0.0001 0.001 0.01 0.1 1; do
                echo "beam $f --beta 1000 --guide $g --tr-weight $w --tie-break random:1 --symmetry full"
            done
        done
    done | run beam_tuning/validation_full_prelim.csv
    ;;
tune)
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
*) echo "usage: $0 prelim|tune" >&2; exit 2 ;;
esac
