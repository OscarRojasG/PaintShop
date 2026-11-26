#!/usr/bin/env bash
# Beam search on the main set (guides lbtr and fragtr) and on the other sets (fragtr), and the guide ablation (none).
source "$(dirname "$0")/common.sh"

for f in $(instances "$MAIN"); do
    for b in 100 1000 10000; do echo "beam $f --beta $b --guide lbtr"; done
done | run beam_lbtr/beam_lbtr_quadratic.csv

for f in $(instances "$MAIN"); do
    for b in 1000 10000; do echo "beam $f --beta $b --guide fragtr"; done
done | TIMING=1 run beam_fragtr/beam_fragtr_quadratic.csv  # reported times; time budget of the SA

for f in $(instances "${OTHER_SETS[@]}"); do
    for b in 1000 10000; do echo "beam $f --beta $b --guide fragtr"; done
done | run beam_fragtr/beam_fragtr_other_sets.csv

for b in 1000 10000; do
    for f in $(instances "$MAIN"); do echo "beam $f --beta $b --guide none"; done
done | run ablation/beam_none_quadratic.csv
