#!/usr/bin/env bash
# Exact optima.
#   2x2: exact 0-1 search (about 0.1 s per instance); without arguments on the main set, with --2x2-other on the 2x2
#        instances of the other sets.
#   3x3: A* with the fragmentation bound, using the best beam search cost as upper bound. It needs a lot of memory
#        (up to ~1.3e9 states, more than 100 GB for 15 colors), so by default it only runs on the instances given as
#        arguments; with --all it runs every 3x3 instance (main and other sets: 120). The reported runs:
#        TIMING=1 MEMORY_KB=160000000 TIMEOUT=8h SHARD=k/2 (two machines with ~190 GB, one process each; 17.5 h
#        per shard), tag experiments-v4.
#   A* on 2x2: with --all-2x2 the same A* runs on every 2x2 instance (main and other sets: 120), so that the reported
#        optima of both sizes come from one method; the 0-1 search above is kept as a cross-check. TIMING=1
#        TIMEOUT=10m.
#
# Usage: scripts/experiments/exact.sh [--2x2-other | --all | --all-2x2 | instance.mix ...]
source "$(dirname "$0")/common.sh"

if [[ $# -eq 0 ]]; then
    instances "$MAIN" | grep "_2_100_" | sed 's/^/exact /' | TIMING=1 TIMEOUT=10m run exact/exact_2x2.csv
    exit 0
fi
if [[ "$1" == "--2x2-other" ]]; then
    instances "${OTHER_SETS[@]}" | grep "_2_100_" | sed 's/^/exact /' | TIMING=1 TIMEOUT=10m run exact/exact_2x2_other_sets.csv
    exit 0
fi

OUT=exact/astar_3x3.csv
if [[ "$1" == "--all" ]]; then
    set -- $(instances "$SETS" | grep -E "instance_[0-9]+_3_100_")
elif [[ "$1" == "--all-2x2" ]]; then
    OUT=exact/astar_2x2.csv
    set -- $(instances "$SETS" | grep -E "instance_[0-9]+_2_100_")
fi
# Upper bound: best cost found by any beam search run on the instance.
for f in "$@"; do
    ub=$(for r in "$EXPERIMENTS_DIR"/beam/*.csv; do csv_select "$r" cost "instance=$f"; done | sort -n | head -1)
    echo "astar $f --ub $ub --max-states-millions 100000"
done | run "$OUT"
