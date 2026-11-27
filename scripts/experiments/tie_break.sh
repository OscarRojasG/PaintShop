#!/usr/bin/env bash
# Sensitivity of the reported results to the tie-break rule of the beam search (not used to choose; the rule was
# selected on the validation set by beam_tuning.sh): the selected configuration ($BEAM) with each of the six
# deterministic rules and the random tie-break with 5 seeds, width 1k on the four sets of the benchmark and width 10k
# on the main set. Costs only.
#
# Usage: scripts/experiments/tie_break.sh
source "$(dirname "$0")/common.sh"
RULES=(progress key generation fill cost-low cost-high random:1 random:2 random:3 random:4 random:5)

{
    for t in "${RULES[@]}"; do
        conf=$(sed -E "s/--tie-break [^ ]+/--tie-break $t/" <<< "$BEAM")
        for f in $(instances "$SETS"); do echo "beam $f --beta 1000 $conf"; done
        for f in $(instances "$MAIN"); do echo "beam $f --beta 10000 $conf"; done
    done
} | run tie_break/benchmark_tie_break.csv
