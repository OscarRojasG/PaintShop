#!/usr/bin/env bash
# Sensitivity of the benchmark results to the tie-break rule (internal record, not reported: the rule is selected on
# the validation set by beam_tuning.sh): $BEAM with each of the five deterministic rules and the random tie-break with
# seeds 1-5, widths 1k and 10k on the four sets of the benchmark. Costs only.
#
# Usage: scripts/experiments/tie_break.sh
source "$(dirname "$0")/common.sh"
RULES=(progress key generation fill cost-high random:1 random:2 random:3 random:4 random:5)
for t in "${RULES[@]}"; do
    conf=$(sed -E "s/--tie-break [^ ]+/--tie-break $t/" <<< "$BEAM")
    for f in $(instances "$SETS"); do
        for b in 1000 10000; do echo "beam $f --beta $b $conf"; done
    done
done | run tie_break/benchmark_tie_break_full.csv
