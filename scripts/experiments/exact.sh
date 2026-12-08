#!/usr/bin/env bash
# Exact optima of the 2x2 and 3x3 instances (and 4x4, below): A* with the fragmentation bound, using as upper bound the
# cost of the beam search with width 10k (selected configuration, deterministic; beam.sh main and other). On 3x3 it
# needs a lot of memory (up to ~1.3e9 states, more than 100 GB for 15 colors): the reported runs used TIMING=1
# MEMORY_KB=160000000 TIMEOUT=8h SHARD=k/2 (two machines with ~190 GB, one process each).
#
# Where the A* finds a solution cheaper than the upper bound, it writes it to
# $EXPERIMENTS_DIR/solutions/astar/<path of the instance under instances/stappert2026>.csv (after the time is taken);
# elsewhere the bound is optimal and the optimal solution is that of the beam search (solutions.sh lcbs).
#
# The 4x4 instances with 5 colors (40: main, initially filled, imbalanced exponential 0.8 and linear 0.08) need far
# more states than the 3x3 ones. A pilot on five of them (pilot-4x4 with MAX_STATES_MILLIONS=400, not reported) reached
# the cap on all five, 2 to 7 levels of f below the upper bound (docs/research_log.md, 2026-12-08).
#
# Usage: scripts/experiments/exact.sh 2x2|3x3|4x4|instance.mix ...
#        scripts/experiments/exact.sh pilot-4x4 instance.mix
#   2x2, 3x3: every instance of that size (main and other sets: 120 each), with the timing protocol (TIMING=1).
#   4x4: every 4x4 instance with 5 colors, likewise.
#   pilot-4x4: one instance, measured with GNU time (RUSAGE=1 in run_jobs.sh, for the peak memory); its result, the
#     report of GNU time and its solution go to $EXPERIMENTS_DIR/exact/pilot_4x4/.
#   instance.mix ...: only those instances, written to exact/astar_instances.csv.
# Environment variable (besides those of run_jobs.sh):
#   MAX_STATES_MILLIONS  the search stops after this many million expanded states, with optimal=0 and the lower bound
#                        reached (default 100000: in practice no limit, only MEMORY_KB and TIMEOUT stop a run)
source "$(dirname "$0")/common.sh"

OUT=exact/astar_instances.csv
SOL="$EXPERIMENTS_DIR/solutions/astar"
case "${1:-}" in
2x2) OUT=exact/astar_2x2.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_2_100_") ;;
3x3) OUT=exact/astar_3x3.csv; set -- $(instances "$SETS" | grep -E "instance_[0-9]+_3_100_") ;;
4x4) OUT=exact/astar_4x4.csv; set -- $(instances "$SETS" | grep -E "/instance_5_4_100_") ;;
pilot-4x4)
    if [[ $# != 2 || ! -f "$2" ]]; then echo "usage: $0 pilot-4x4 instance.mix" >&2; exit 2; fi
    name="${2#"$SETS"/}"
    OUT="exact/pilot_4x4/${name%.mix}.csv"
    SOL="$EXPERIMENTS_DIR/exact/pilot_4x4/solutions"
    export RUSAGE=1
    shift
    ;;
""|-*) echo "usage: $0 2x2|3x3|4x4|instance.mix ... or $0 pilot-4x4 instance.mix" >&2; exit 2 ;;
esac
# Upper bound: cost of the beam search with width 10k on the instance.
jobs=""
for f in "$@"; do
    ub=$(for r in "$EXPERIMENTS_DIR"/beam/beam_{quadratic,other_sets}.csv; do
        csv_select "$r" cost "instance=$f" beta=10000 run_cap=0
    done)
    [[ "$ub" =~ ^[0-9]+$ ]] || { echo "no single beam search 10k result for $f" >&2; exit 1; }
    sol="$SOL/${f#"$SETS"/}"
    mkdir -p "$(dirname "$sol")"
    jobs+="astar $f --ub $ub --max-states-millions ${MAX_STATES_MILLIONS:-100000} --solution-out ${sol%.mix}.csv"$'\n'
done
printf "%s" "$jobs" | run "$OUT"
