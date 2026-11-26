#!/usr/bin/env bash
# Diagnostics of the tie-break rules of the beam search (guide fragtr, width 1k, main set of the validation set):
# per-level ties at the cut of the beam and diversity of the kept states (--stats-out), to explain why the rules
# differ. Writes diagnostics/<rule>/<instance>.csv and diagnostics/beam_fragtr_b1000.csv.
source "$(dirname "$0")/common.sh"
RULES=(progress key generation fill cost-low cost-high random:1 random:2 random:3 random:4 random:5)

for t in "${RULES[@]}"; do
    d="$EXPERIMENTS_DIR/diagnostics/${t/:/_}"
    mkdir -p "$d"
    for f in $(instances instances/validation/quadratic_buffer); do
        echo "beam $f --beta 1000 --guide fragtr --tie-break $t --stats-out $d/$(basename "$f" .mix).csv"
    done
done | run diagnostics/beam_fragtr_b1000.csv
