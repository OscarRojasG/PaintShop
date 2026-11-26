#!/usr/bin/env bash
# Exact optima.
#   2x2: exact 0-1 search (about 0.1 s per instance).
#   3x3: A* with the fragmentation bound, using the best beam search cost as upper bound. It needs a lot of memory
#        (up to ~1.3e9 states, more than 100 GB for 15 colors), so by default it only runs on the instances given as
#        arguments; with --all it runs every 3x3 instance (main and other sets). The reported runs used
#        MEMORY_KB=160000000 and --max-states-millions 100000 on a large-memory server.
#
# Usage: scripts/experiments/exact.sh [--all | instance.mix ...]
source "$(dirname "$0")/common.sh"

if [[ $# -eq 0 ]]; then
    instances "$MAIN" | grep "_2_100_" | sed 's/^/exact /' | TIMEOUT=10m run exact/exact_2x2.txt
    exit 0
fi

if [[ "$1" == "--all" ]]; then
    set -- $(instances "$SETS" | grep -E "instance_[0-9]+_3_100_")
fi
# Upper bound: best cost found by any beam search run on the instance.
for f in "$@"; do
    ub=$(grep -h "^$f beam " experiments/beam_*/*.txt | sed -E 's/.* cost=([0-9]+).*/\1/' | sort -n | head -1)
    echo "astar $f --ub $ub --max-states-millions 100000"
done | run exact/astar_3x3.txt
