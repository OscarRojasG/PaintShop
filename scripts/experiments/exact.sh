#!/usr/bin/env bash
# Exact optima of the 2x2 and 3x3 instances: A* with the fragmentation bound, using the best beam search cost as upper
# bound. On 3x3 it needs a lot of memory (up to ~1.3e9 states, more than 100 GB for 15 colors): the reported runs used
# TIMING=1 MEMORY_KB=160000000 TIMEOUT=8h SHARD=k/2 (two machines with ~190 GB, one process each).
#
# Usage: scripts/experiments/exact.sh 2x2|3x3|instance.mix ...
#   2x2, 3x3: every instance of that size (main and other sets: 120 each), with the timing protocol (TIMING=1).
source "$(dirname "$0")/common.sh"

OUT=exact/astar_instances.csv
case "${1:-}" in
2x2) OUT=exact/astar_2x2_v11.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_2_100_") ;;
3x3) OUT=exact/astar_3x3_v11.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_3_100_") ;;
"") echo "usage: $0 2x2|3x3|instance.mix ..." >&2; exit 2 ;;
esac
# Upper bound: best cost found by any beam search run on the instance.
for f in "$@"; do
    ub=$(for r in "$EXPERIMENTS_DIR"/beam/*.csv; do csv_select "$r" cost "instance=$f"; done | sort -n | head -1)
    echo "astar $f --ub $ub --max-states-millions 100000"
done | run "$OUT"
