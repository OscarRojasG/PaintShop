#!/usr/bin/env bash
# Runs every experiment that fits on a workstation, on the four sets of the benchmark. Not included: the A* runs on 3x3
# instances, which need a large-memory machine (see exact.sh), and the discarded methods (hybrid.sh, sa.sh, lns.sh: see
# docs/research_log.md).
#
# Usage: scripts/experiments/run_all.sh select|costs|timed|final
#   select: calibration on the validation set (beam search: bound x transition weight x tie-break; Epping's DP).
#           Then run `python scripts/analysis/selection.py` and set the selected beam search in $BEAM (common.sh).
#   costs:  experiments on the benchmark whose times are not reported (parallel).
#   timed:  experiments on the benchmark whose times are reported (timing protocol, one process per machine).
#   final:  experiments that need the results of `timed` (upper bounds from the beam search).
# With SHARD=k/n, `costs` and `timed` can be split across machines (merge the parts with merge_shards.sh before
# `final`).
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"

case "${1:-}" in
select)
    "$D/beam_tuning.sh" tune
    "$D/beam_tuning.sh" tune-ext
    "$D/epping.sh" validation
    ;;
costs)
    "$D/greedy.sh"
    "$D/beam.sh" ablation
    "$D/tie_break.sh"
    "$D/flow.sh"
    "$D/beam.sh" curve
    "$D/beam.sh" curve-other
    ;;
timed)
    "$D/beam.sh" main
    "$D/beam.sh" other
    "$D/beam.sh" small
    "$D/exact.sh"
    "$D/exact.sh" --2x2-other
    "$D/epping.sh" benchmark
    "$D/epping.sh" benchmark-other
    ;;
final)
    "$D/decoder_completeness.sh"
    "$D/decoder_completeness.sh" other
    ;;
*) echo "usage: $0 select|costs|timed|final" >&2; exit 2 ;;
esac
