#!/usr/bin/env bash
# Ablation of the tie-break rule of the beam search, for the guides fragtr (proposed) and lbtr.
#   Rules: six deterministic rules, and a random tie-break with 5 seeds whose spread measures how much the result
#   depends on ties by chance.
#   Parts: fragtr1k (width 1k on the four sets), fragtr10k (width 10k on the main set), lbtr (widths 1k and 10k on
#   the main set; lbtr only appears in the ablation of the guide, which uses the main set).
#
# Usage: scripts/experiments/tie_break.sh validation|benchmark [fragtr1k|fragtr10k|lbtr]   (default: all parts)
#   validation (instances/validation/): selects the rule of each guide: the rule with the lowest total cost over all
#     its validation runs (every instance and width); the random tie-break is one rule, with the mean over its seeds.
#   benchmark (instances/stappert2026/): sensitivity of the reported results to the tie-break (not used to choose).
source "$(dirname "$0")/common.sh"
case "${1:-}" in
    validation) ROOT_SET=instances/validation ;;
    benchmark) ROOT_SET=$SETS ;;
    *) echo "usage: $0 validation|benchmark [fragtr1k|fragtr10k|lbtr]" >&2; exit 2 ;;
esac
PARTS="${2:-fragtr1k fragtr10k lbtr}"
RULES=(progress key generation fill cost-low cost-high random:1 random:2 random:3 random:4 random:5)

for part in $PARTS; do
    case $part in
    fragtr1k)
        for t in "${RULES[@]}"; do
            for f in $(instances "$ROOT_SET"); do echo "beam $f --beta 1000 --guide fragtr --tie-break $t"; done
        done | run "tie_break/$1_fragtr_b1000_all_sets.csv"
        ;;
    fragtr10k | lbtr)
        g=${part%10k}
        for t in "${RULES[@]}"; do
            for f in $(instances "$ROOT_SET/quadratic_buffer"); do
                for b in $([[ $g == lbtr ]] && echo "1000 10000" || echo 10000); do
                    echo "beam $f --beta $b --guide $g --tie-break $t"
                done
            done
        done | run "tie_break/$1_${g}_quadratic.csv"
        ;;
    *) echo "unknown part $part" >&2; exit 2 ;;
    esac
done
