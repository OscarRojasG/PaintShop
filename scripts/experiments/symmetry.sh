#!/usr/bin/env bash
# Lane symmetry of the beam search: local (one successor per class of identical lanes; the reported results up to
# experiments-v5) vs full (states that differ only by a permutation of lanes are merged, as in Epping 2004, Sec. 7.2.2).
# Exploratory phase, on the representative subset of the validation set (instances/validation/subset25.txt, 198
# instances, ~25 % of every group), with the selected configuration ($BEAM).
#
# Usage: scripts/experiments/symmetry.sh diag|curve
#   diag:  local symmetry, widths 1k and 10k, seed 1: per-level statistics (--stats-out), in particular perm_dups, the
#          number of kept states that are a permutation of another kept state (E0). Statistics in
#          diagnostics/symmetry/b<width>/<instance path with / replaced by _>.csv.
#   curve: quality/time curve of both modes, widths 100 to 30k, seeds 1-5, PINNED processes (as beam.sh curve), so
#          that the modes can be compared at equal time (E2, exploratory). Rule fixed before running: full symmetry
#          is adopted if, at the mean time of local symmetry with width 10k, it lowers the total cost of the subset by
#          at least 0.5 % (cost of full interpolated linearly in log time between its widths); if it is adopted,
#          every experiment is repeated from scratch, including the calibration.
source "$(dirname "$0")/common.sh"
SUBSET=$(grep -v '^#' instances/validation/subset25.txt)

case "${1:-}" in
diag)
    for b in 1000 10000; do
        d="$EXPERIMENTS_DIR/diagnostics/symmetry/b$b"
        mkdir -p "$d"
        for f in $SUBSET; do
            n=${f#instances/validation/}
            echo "beam $f --beta $b $BEAM --symmetry local --stats-out $d/${n//\//_}.csv"
        done
    done | run symmetry/validation_diag.csv
    ;;
curve)
    for f in $SUBSET; do
        for sym in local full; do
            for b in 100 300 1000 3000 10000 30000; do
                for s in 1 2 3 4 5; do echo "beam $f --beta $b ${BEAM/random:1/random:$s} --symmetry $sym"; done
            done
        done
    done | shuf --random-source=<(yes) | TIMING=0 PINNED="${PINNED:-20}" run symmetry/validation_curve.csv
    ;;
*) echo "usage: $0 diag|curve" >&2; exit 2 ;;
esac
