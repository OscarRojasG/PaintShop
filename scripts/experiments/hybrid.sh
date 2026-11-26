#!/usr/bin/env bash
# Hybrid (discarded): beam search with width 1k, then SA for 55 s starting from its lane assignment.
source "$(dirname "$0")/common.sh"
TUNE=(10_3_100_1 10_5_100_1 15_5_100_1 15_6_100_1 10_8_100_1 15_8_100_1)
ASG="$(mktemp -d)"
trap 'rm -rf "$ASG"' EXIT

# Lane assignments of the beam search (written by the beam solver; not results by themselves).
for f in $(instances "$MAIN"); do
    echo "beam $f --beta 1000 --guide fragtr --assignment-out $ASG/$(basename "$f" .mix).txt"
done | OVERWRITE=1 OUT_DIR="$ASG" run beam_assignments.txt

hyb() { echo "sa $1 --time-limit 55 --decoder-width $2 --final-width 5000 --t0 $3 --tf 0.01 --seed 1 --init-assignment $ASG/$(basename "$1" .mix).txt"; }

for i in "${TUNE[@]}"; do
    for c in "0.1 10" "0.3 10" "0.5 10" "0.1 30" "0.3 30"; do set -- $c; hyb "$MAIN/instance_$i.mix" "$2" "$1"; done
done | run hybrid/hybrid_tuning.txt

for f in $(instances "$MAIN"); do hyb "$f" 30 0.1; done | run hybrid/hybrid_60s.txt
