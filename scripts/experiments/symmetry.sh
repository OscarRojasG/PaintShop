#!/usr/bin/env bash
# Lane symmetry of the beam search (internal record, not reported): local (one successor per class of identical
# lanes) vs full (states that differ only by a permutation of lanes are merged, as in Epping 2004, Sec. 7.2.2), at
# equal time. Run with the configuration selected under local symmetry (random tie-break, seeds 1-5) on the
# representative subset of the validation set (instances/validation/subset25.txt, 198 instances), widths 100 to 30k,
# PINNED processes. Its result made full symmetry the standard of every method.
#
# Usage: scripts/experiments/symmetry.sh
source "$(dirname "$0")/common.sh"
for f in $(grep -v '^#' instances/validation/subset25.txt); do
    for sym in local full; do
        for b in 100 300 1000 3000 10000 30000; do
            for s in 1 2 3 4 5; do
                echo "beam $f --beta $b --guide frag --tr-weight 0.4 --tie-break random:$s --symmetry $sym"
            done
        done
    done
done | shuf --random-source=<(yes) | TIMING=0 PINNED="${PINNED:-20}" run symmetry/validation_curve.csv
