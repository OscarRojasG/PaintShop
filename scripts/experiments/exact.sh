#!/usr/bin/env bash
# Exact optima of the 2x2 and 3x3 instances: A* with the fragmentation bound, using as upper bound the cost of the beam
# search with width 10k (selected configuration, deterministic; beam.sh main and other). On 3x3 it needs a lot of memory
# (up to ~1.3e9 states, more than 100 GB for 15 colors): the reported runs used TIMING=1 MEMORY_KB=160000000
# TIMEOUT=8h SHARD=k/2 (two machines with ~190 GB, one process each).
#
# Where the A* finds a solution cheaper than the upper bound, it writes it to
# $EXPERIMENTS_DIR/solutions/astar/<path of the instance under instances/stappert2026>.csv (after the time is taken);
# elsewhere the bound is optimal and the optimal solution is that of the beam search (solutions.sh lcbs).
#
# Usage: scripts/experiments/exact.sh 2x2|3x3|instance.mix ...
#   2x2, 3x3: every instance of that size (main and other sets: 120 each), with the timing protocol (TIMING=1).
source "$(dirname "$0")/common.sh"

OUT=exact/astar_instances.csv
case "${1:-}" in
2x2) OUT=exact/astar_2x2.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_2_100_") ;;
3x3) OUT=exact/astar_3x3.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_3_100_") ;;
"") echo "usage: $0 2x2|3x3|instance.mix ..." >&2; exit 2 ;;
esac
# Upper bound: cost of the beam search with width 10k on the instance.
jobs=""
for f in "$@"; do
    ub=$(for r in "$EXPERIMENTS_DIR"/beam/beam_{quadratic,other_sets}.csv; do
        csv_select "$r" cost "instance=$f" beta=10000 run_cap=0
    done)
    [[ "$ub" =~ ^[0-9]+$ ]] || { echo "no single beam search 10k result for $f" >&2; exit 1; }
    sol="$EXPERIMENTS_DIR/solutions/astar/${f#"$SETS"/}"
    mkdir -p "$(dirname "$sol")"
    jobs+="astar $f --ub $ub --max-states-millions 100000 --solution-out ${sol%.mix}.csv"$'\n'
done
printf "%s" "$jobs" | TIMING=1 run "$OUT"
