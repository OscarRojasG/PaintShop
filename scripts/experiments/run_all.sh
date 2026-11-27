#!/usr/bin/env bash
# Runs every experiment that fits on a workstation. Not included: the A* runs on 3x3 instances, which need a
# large-memory machine (see exact.sh); the flow experiment (flow.sh), whose penalty is calibrated separately; and the
# discarded methods (hybrid.sh, sa.sh, lns.sh: see docs/research_log.md).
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
    "$D/beam.sh" other
    "$D/beam.sh" ablation
    "$D/tie_break.sh"
    ;;
timed)
    "$D/beam.sh" main
    "$D/exact.sh"
    "$D/epping.sh" benchmark
    ;;
final) "$D/decoder_completeness.sh" ;;
*) echo "usage: $0 select|costs|timed|final" >&2; exit 2 ;;
esac
