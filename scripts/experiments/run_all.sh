#!/usr/bin/env bash
# Runs every reported experiment, on the validation set, on the four sets of the benchmark and on the longer sequences
# of the scalability set. Not included: the A* runs on 3x3 instances, which need a large-memory machine (exact.sh 3x3).
#
# Usage: scripts/experiments/run_all.sh select|costs|timed
#   select: calibration on the validation set (beam search and Epping's DP). Then check the selection with
#           scripts/paper/make_paper.py (Section 6.1 of numbers.txt) and set the selected beam search in $BEAM
#           (common.sh) and Epping's in epping.sh.
#   costs:  experiments whose times are not reported, or are only compared with each other (parallel).
#   timed:  experiments whose times are reported (timing protocol, one process per machine).
# With SHARD=k/n an experiment can be split across machines (merge the parts with merge_shards.sh).
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"

case "${1:-}" in
select)
    "$D/beam_tuning.sh" prelim
    "$D/beam_tuning.sh" tune
    "$D/epping.sh" validation
    ;;
costs)
    "$D/greedy.sh"
    "$D/beam.sh" ablation
    "$D/flow.sh"
    "$D/beam.sh" curve
    "$D/epping.sh" budget-fit
    "$D/epping.sh" curve
    ;;
timed)
    "$D/beam.sh" main
    "$D/beam.sh" other
    "$D/beam.sh" small
    "$D/epping.sh" benchmark
    "$D/exact.sh" 2x2
    "$D/scalability.sh" lcbs
    "$D/scalability.sh" rhdp
    ;;
*) echo "usage: $0 select|costs|timed" >&2; exit 2 ;;
esac
