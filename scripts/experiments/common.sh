#!/usr/bin/env bash
# Shared definitions for the experiment scripts (sourced, not executed).
#
# Paths come from settings.env / settings.local.env (scripts/settings.sh). Every experiment writes its raw results to
# $EXPERIMENTS_DIR/<experiment>/<file>.csv; run_jobs.sh refuses to overwrite existing results unless OVERWRITE=1. To
# reproduce an experiment without touching them, set another directory, e.g. EXPERIMENTS_DIR=/tmp/rerun.
# Instance paths are relative to DATA_DIR (the working directory of the experiments).
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/settings.sh"
cd "$DATA_DIR"
SETS=instances/stappert2026
MAIN="$SETS/quadratic_buffer"
OTHER_SETS=("$SETS/initially_filled_buffer" "$SETS/rectangular_buffer" "$SETS/imbalanced_color_distributions")

# Instances of a folder (recursive), sorted.
instances() { find "$@" -name "*.mix" | sort; }

# run <output file relative to EXPERIMENTS_DIR>: reads job lines from stdin and runs them.
run() {
    local jobs
    jobs="$(mktemp)"
    cat > "$jobs"
    "$ROOT/scripts/experiments/run_jobs.sh" "$jobs" "$EXPERIMENTS_DIR/$1"
    rm -f "$jobs"
}

# csv_select <file.csv> <columns> [column=value ...]: prints the given columns (comma-separated names) of the rows that
# satisfy every condition, separated by spaces. Example: csv_select results.csv instance,time beta=10000
csv_select() {
    local file=$1 cols=$2
    shift 2
    awk -F, -v cols="$cols" -v conds="$*" '
        NR == 1 { for (i = 1; i <= NF; i++) idx[$i] = i; nc = split(cols, cl, ","); nf = split(conds, cd, " "); next }
        {
            for (j = 1; j <= nf; j++) { split(cd[j], kv, "="); if ($idx[kv[1]] != kv[2]) next }
            line = $idx[cl[1]]
            for (j = 2; j <= nc; j++) line = line " " $idx[cl[j]]
            print line
        }' "$file"
}

# Configuration of the beam search selected on the validation set (notebooks/validation.ipynb; see
# beam_tuning.sh): bound of the guide, weight of the transitions and tie-break. Used by every experiment that runs the
# proposed beam search, including the start of the LNS.
# Up to experiments-v9 (local lane symmetry): "--guide frag --tr-weight 0.4 --tie-break random:1", with seeds 1-5 (the
# results in the files without the suffix _full). With full lane symmetry the calibration was repeated (beam_tuning.sh
# tune-full) and selected the deterministic tie-break fill: one run per instance, results in the files *_full.csv.
BEAM="--guide frag --tr-weight 0.4 --tie-break fill --symmetry full"
