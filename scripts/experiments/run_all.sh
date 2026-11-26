#!/usr/bin/env bash
# Runs every experiment that fits on a workstation, in two stages. Not included: the A* runs on 3x3 instances, which
# need a large-memory machine (see exact.sh), and the discarded hybrid (hybrid.sh).
#
# Usage: scripts/experiments/run_all.sh select|report
#   select: calibration on the validation set (tie-break of the beam search for each guide, SA, Epping's DP).
#           Then run `python scripts/analysis/selection.py`, set the selected configurations (the beam search
#           default tie-break in src/solvers/beam_search.hpp and --tie-break for lbtr in beam.sh and flow.sh, the
#           variables at the top of sa.sh, the Epping configuration in the analysis) and rebuild.
#   report: every experiment on the benchmark, with the selected configurations. About 6 hours with JOBS=10.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"

case "${1:-}" in
select)
    "$D/tie_break.sh" validation
    "$D/epping.sh" validation
    "$D/sa.sh" tune
    ;;
report)
    "$D/greedy.sh"
    "$D/beam.sh"
    "$D/flow.sh"
    "$D/epping.sh" benchmark
    "$D/exact.sh"
    "$D/decoder_completeness.sh"
    "$D/sa.sh" run
    "$D/tie_break.sh" benchmark
    ;;
*) echo "usage: $0 select|report" >&2; exit 2 ;;
esac
