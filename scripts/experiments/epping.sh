#!/usr/bin/env bash
# Rolling-horizon DP adapted from Epping (2004): both end-state rules, windows 4, 6 and 8, 50000 states per window.
#
# Lane symmetry: the runs up to experiments-v5 used local symmetry (then the only one implemented); Epping keeps the
# lanes in lexicographic order (full symmetry, Sec. 7.2.2), which is now the default of the solver. The modes *-full
# repeat the experiments with full symmetry, into new files. From experiments-v9, full symmetry also generates the
# successors in canonical lane order, so the search is invariant to the numbering of the lanes (tests/invariance.py);
# the files *_full.csv / epping_full_benchmark.csv (v6-v8, index order) are superseded by *_full_canon.csv /
# epping_full_canon_benchmark.csv. From experiments-v11 (same results, faster implementation): *_v11.csv.
#
#   benchmark-full: the configuration selected on validation-full, (bound, 6), M = 50000, with full symmetry, on the
#               four sets of the benchmark, with the timing protocol (TIMING=1). Only the selected configuration.
#
# Usage: scripts/experiments/epping.sh validation|validation-full|benchmark|benchmark-other|benchmark-full|curve|
#                                       budget-fit-full|curve-full (see the comments of these two modes)
#   validation: the 6 configurations on the four sets of the validation set. Rule fixed before running: the
#               configuration with the lowest total cost is the one reported (notebooks/validation.ipynb).
#   benchmark:  the 6 configurations on the main set of the benchmark (the selected one is reported; the best of
#               the 6 per instance is reported as an oracle), with the timing protocol (TIMING=1, see run_jobs.sh).
#   benchmark-other: the same on the other three sets.
#   curve:      quality/time curve of the selected configuration (bound, window 6) on the four sets, for the figure of
#               the beam search curve (beam.sh curve): M is a budget, like the width of the beam search, so instead
#               of choosing one value, Epping is run with the six values of M whose mean CPU time on the main set
#               matches the widths of the beam search curve (100, 300, 1k, 3k, 10k, 30k). The values come from a fit
#               of time vs M (M from 500 to 300k) on the 170 validation instances of the main set, under the same
#               conditions (experiments/epping/validation_budget_fit.csv), interpolated in log-log scale and rounded.
#               PINNED processes, like the beam search curve: the times can be compared with it, but they are not
#               those of the timing protocol. The first value was 250 in the reported run, which ran faster than width
#               100 (0.12 s vs 0.18 s on the main set); M = 400 was then run separately on the same node and binary
#               (epping/quality_time_all_sets_m400.csv, with M = 250 repeated as a control) and replaces it.
source "$(dirname "$0")/common.sh"
case "${1:-}" in
    validation) SET=(instances/validation); OUT=epping/validation_epping_all_sets.csv; SYM=local ;;
    validation-full) SET=(instances/validation); OUT=epping/validation_epping_all_sets_full_canon.csv; SYM=full ;;
    benchmark) SET=("$MAIN"); OUT=epping/epping_quadratic.csv; SYM=local; export TIMING=1 ;;  # reported times
    benchmark-other) SET=("${OTHER_SETS[@]}"); OUT=epping/epping_other_sets.csv; SYM=local; export TIMING=1 ;;
    benchmark-full)
        for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
            echo "epping $f --select bound --window 6 --max-states 50000 --symmetry full"
        done | TIMING=1 TIMEOUT=30m run epping/epping_benchmark_v11.csv
        exit 0
        ;;
    curve)
        for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
            for m in 400 1500 6000 20000 75000 250000; do
                echo "epping $f --select bound --window 6 --max-states $m --symmetry local"
            done
        done | TIMING=0 PINNED="${PINNED:-20}" TIMEOUT=30m run epping/quality_time_all_sets.csv
        exit 0
        ;;
    budget-fit-full)
        # Fit of time vs M for the curve, as for the reported curve up to v9 (validation_budget_fit.csv, run then
        # without a mode): (bound, 6), M from 500 to 300k, the 170 validation instances of the main set, PINNED like
        # the beam search curve, full symmetry.
        for f in $(instances instances/validation/quadratic_buffer); do
            for m in 500 1500 5000 15000 50000 150000 300000; do
                echo "epping $f --select bound --window 6 --max-states $m --symmetry full"
            done
        done | TIMING=0 PINNED="${PINNED:-20}" TIMEOUT=30m run epping/validation_budget_fit_v11.csv
        exit 0
        ;;
    curve-full)
        # The curve with full symmetry. EPPING_M: the six values of M whose mean time on the main set matches the
        # widths of the beam search curve with full symmetry (beam.sh curve), from budget-fit-full.
        [[ -n "${EPPING_M:-}" ]] || { echo "curve-full: set EPPING_M (six values of M)" >&2; exit 2; }
        for f in $(instances "$MAIN" "${OTHER_SETS[@]}"); do
            for m in $EPPING_M; do
                echo "epping $f --select bound --window 6 --max-states $m --symmetry full"
            done
        done | TIMING=0 PINNED="${PINNED:-20}" TIMEOUT=30m run epping/quality_time_all_sets_v11.csv
        exit 0
        ;;
    *) echo "usage: $0 validation|validation-full|benchmark|benchmark-other|benchmark-full|curve|budget-fit-full|curve-full" >&2
       exit 2 ;;
esac

for f in $(instances "${SET[@]}"); do
    for sel in cost bound; do
        for w in 4 6 8; do echo "epping $f --select $sel --window $w --max-states 50000 --symmetry $SYM"; done
    done
done | TIMEOUT=30m run "$OUT"
