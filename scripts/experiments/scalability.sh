#!/usr/bin/env bash
# Scalability in the length of the sequence: the selected LCBS and RH-DP on the scalability set (instances/scalability/,
# see its SOURCE.md: 10 colors, buffers 4x4 and 8x8, N = 500 and 1000, 10 instances per group), which extends the
# 10-color 4x4 and 8x8 groups of the main set (N = 100; beam.sh main, epping.sh benchmark). Every mode uses the timing
# protocol (TIMING=1, one process per machine).
#
# Usage: scripts/experiments/scalability.sh pilot|lcbs|rhdp
#   pilot: the first instance of each group (index 0) with both methods: its times set TIMEOUT and the number of parts
#          (SHARD) of the other two modes.
#   lcbs:  beam search with the selected configuration ($BEAM), widths 1k and 10k, every instance.
#   rhdp:  RH-DP with the selected configuration (epping.sh), M = 50000, every instance.
# Results in $EXPERIMENTS_DIR/scalability/: pilot_lcbs.csv and pilot_rhdp.csv (not kept in the repository), lcbs.csv,
# rhdp.csv. TIMEOUT applies to every job (default 30m). The jobs are listed so that SHARD=k/n with n dividing 10
# gives every part the same number of instances of each group (in lcbs, with both widths).
#
# lcbs and rhdp also write the solution of every run (after the time is taken, so the option does not change the
# times): for instances/scalability/<path>.mix, $EXPERIMENTS_DIR/solutions/scalability/<method>/<path>.csv, with
# method lcbs_1k, lcbs_10k or rhdp (as in solutions.sh).
source "$(dirname "$0")/common.sh"
SCALABILITY=instances/scalability
EPPING=$(sed -n 's/^SELECTED="\(.*\)"$/\1/p' "$ROOT/scripts/experiments/epping.sh")
export TIMEOUT="${TIMEOUT:-30m}"

# out <method> <instance>: path of the solution file (its folder is created).
out() {
    local p="$EXPERIMENTS_DIR/solutions/scalability/$1/${2#"$SCALABILITY"/}"
    mkdir -p "$(dirname "$p")"
    echo "${p%.mix}.csv"
}
# lcbs_jobs / rhdp_jobs <instances...>: the jobs of each method, all instances of one width before the next; with
# SOL=1 every job writes its solution.
lcbs_jobs() {
    local b f
    for b in 1000 10000; do
        for f in "$@"; do
            echo "beam $f --beta $b $BEAM${SOL:+ --solution-out $(out "lcbs_$((b / 1000))k" "$f")}"
        done
    done
}
rhdp_jobs() {
    local f
    for f in "$@"; do
        echo "epping $f $EPPING --max-states 50000${SOL:+ --solution-out $(out rhdp "$f")}"
    done
}

case "${1:-}" in
pilot)
    first=$(instances "$SCALABILITY" | grep -E "_0\.mix$")
    lcbs_jobs $first | TIMING=1 run scalability/pilot_lcbs.csv
    rhdp_jobs $first | TIMING=1 run scalability/pilot_rhdp.csv
    ;;
lcbs) SOL=1 lcbs_jobs $(instances "$SCALABILITY") | TIMING=1 run scalability/lcbs.csv ;;
rhdp) SOL=1 rhdp_jobs $(instances "$SCALABILITY") | TIMING=1 run scalability/rhdp.csv ;;
*) echo "usage: $0 pilot|lcbs|rhdp" >&2; exit 2 ;;
esac
