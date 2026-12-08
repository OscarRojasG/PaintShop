#!/usr/bin/env bash
# Runs a list of jobs and writes one CSV row per job to an output file (with the solver's header).
#
# Usage: scripts/experiments/run_jobs.sh <jobs_file> <output.csv>
#   Each line of <jobs_file> holds the arguments of one call to the paintshop binary, all with the same solver, e.g.
#     beam instances/stappert2026/quadratic_buffer/instance_10_3_100_0.mix --beta 1000 --guide fragtr
#   Jobs that fail (error, time or memory limit) are listed in <output.csv>.failed.
#
# Environment variables:
#   JOBS       parallel processes (default: half of the cores); ignored with TIMING=1
#   TIMING     set to 1 for experiments whose times are reported or whose results depend on time (the SA): one
#              process at a time, pinned to one core (CPU_CORE, default 2), on a machine with nothing else running
#   PINNED     n: n processes, each pinned to its own core (half of them on each socket) and running its share of
#              the jobs in sequence; for calibrations that depend on time, where all configurations must run under
#              the same conditions but the times are not reported. Jobs are assigned in turn, so they should take
#              similar times. Overrides JOBS and TIMING
#   SHARD      k/n: run only the jobs k, k+n, k+2n, ... (k from 1) and write <output.csv>.shard-k-of-n, to split an
#              experiment across machines; merge the parts with merge_shards.sh
#   TIMEOUT    time limit per job, e.g. 30m (default: none)
#   MEMORY_KB  virtual memory limit per job in KB (default: none)
#   RUSAGE     set to 1 to run every job under GNU time (time -v) and keep its reports in <output.csv>.rusage, in the
#              order the jobs end: CPU time, peak resident memory (which the cluster does not record), exit status, ...
#              A job stopped by TIMEOUT leaves no report
#   TIME_BIN   absolute path of GNU time for RUSAGE (default /usr/bin/time); e.g. a copy taken from another machine
#              where the compute nodes do not have it
#   OVERWRITE  set to 1 to replace an existing output file (default: refuse, to protect the reported results)
#
# Times are CPU time of the process (see src/utils/timer.hpp). Rows are first appended to a file on the local disk of
# the machine ($TMPDIR, default /tmp) and copied to the output at the end, because concurrent appends to a file on a
# network file system (e.g. NFS) can overwrite each other. Different jobs must not write the same output file.
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/settings.sh"   # ROOT, DATA_DIR, ...
BIN="${BIN:-$ROOT/build/paintshop}"
JOBS="${JOBS:-$(( ($(nproc) + 1) / 2 ))}"
TIMEOUT="${TIMEOUT:-0}"
MEMORY_KB="${MEMORY_KB:-unlimited}"
PIN=""
PINNED="${PINNED:-0}"
if [[ "$PINNED" != "0" ]]; then
    JOBS=$PINNED
elif [[ "${TIMING:-0}" == "1" ]]; then
    JOBS=1
    if command -v taskset > /dev/null; then PIN="taskset -c ${CPU_CORE:-2}"; fi
fi

jobs_file="$(realpath "$1")"
out="$(realpath -m "$2")"
cd "$DATA_DIR"   # instance paths in the jobs are relative to DATA_DIR
if [[ ! -x "$BIN" ]]; then
    echo "paintshop binary not found at $BIN (build it first, see README)" >&2
    exit 1
fi
# The stderr of the jobs is discarded, so TIMEOUT and GNU time are checked here, on the machine that runs the jobs.
if ! timeout "$TIMEOUT" true 2> /dev/null; then
    echo "invalid TIMEOUT=$TIMEOUT (a number with an optional unit s, m, h or d, e.g. 90m)" >&2
    exit 1
fi
TIME_BIN="${TIME_BIN:-/usr/bin/time}"
if [[ "${RUSAGE:-0}" == "1" ]] && ! "$TIME_BIN" -o /dev/null true 2> /dev/null; then
    echo "RUSAGE=1 needs GNU time, which does not run as $TIME_BIN on $(hostname) (set TIME_BIN)" >&2
    exit 1
fi
local_dir="$(mktemp -d "${TMPDIR:-/tmp}/run_jobs.XXXXXX")"
trap 'rm -rf "$local_dir"' EXIT
if [[ -n "${SHARD:-}" ]]; then
    k=${SHARD%/*}
    n=${SHARD#*/}
    awk -v k="$k" -v n="$n" '(NR - 1) % n == k - 1' "$jobs_file" > "$local_dir/jobs"
    jobs_file="$local_dir/jobs"
    out="$out.shard-$k-of-$n"
fi
if [[ -s "$out" && "${OVERWRITE:-0}" != "1" ]]; then
    echo "refusing to overwrite $out (set OVERWRITE=1 or write somewhere else)" >&2
    exit 1
fi
solver="$(head -1 "$jobs_file" | awk '{print $1}')"
if awk -v s="$solver" '$1 != s {exit 1}' "$jobs_file"; then :; else
    echo "all jobs of a file must use the same solver ($solver)" >&2
    exit 1
fi
mkdir -p "$(dirname "$out")"
echo "running $(wc -l < "$jobs_file") jobs with $JOBS processes${PIN:+ (pinned: $PIN)} -> $out"
RUSAGE_CMD=""
if [[ "${RUSAGE:-0}" == "1" ]]; then RUSAGE_CMD="$TIME_BIN -v -a -o $local_dir/rusage"; fi
export BIN TIMEOUT MEMORY_KB RUSAGE_CMD FAILED="$local_dir/failed"
: > "$FAILED"
# Runs the jobs listed in file $1 with $2 parallel processes, prefixing each command with $3 (e.g. taskset).
run_list() {
    PIN="$3" xargs -P "$2" -L1 -a "$1" bash -c '
        ulimit -v "$MEMORY_KB"
        timeout "$TIMEOUT" $PIN $RUSAGE_CMD "$BIN" "$@" 2>/dev/null || echo "$*" >> "$FAILED"
    ' _
}
if [[ "$PINNED" != "0" ]]; then
    # PINNED cores, the same number on each socket, skipping the first core of each socket (system activity).
    read -r -a cores <<< "$(lscpu -p=CPU,SOCKET | grep -v '^#' | awk -F, -v n="$PINNED" '
        {cpus[$2] = cpus[$2] " " $1; if ($2 + 1 > ns) ns = $2 + 1}
        END {
            per = int((n + ns - 1) / ns)
            for (s = 0; s < ns; s++) {
                m = split(cpus[s], c, " ")
                for (j = 2; j <= m && j <= per + 1 && out < n; j++) {printf "%s ", c[j]; out++}
            }
        }')"
    if (( ${#cores[@]} != PINNED )); then
        echo "cannot pin $PINNED processes on this machine" >&2
        exit 1
    fi
    echo "cores: ${cores[*]}"
    for i in "${!cores[@]}"; do
        awk -v i="$i" -v n="$PINNED" '(NR - 1) % n == i' "$jobs_file" > "$local_dir/jobs.$i"
        run_list "$local_dir/jobs.$i" 1 "taskset -c ${cores[$i]}" > "$local_dir/rows.$i" &
    done
    wait
    cat "$local_dir"/rows.* > "$local_dir/rows"
else
    run_list "$jobs_file" "$JOBS" "$PIN" > "$local_dir/rows"
fi
{ "$BIN" header "$solver"; cat "$local_dir/rows"; } > "$out"
if [[ -n "$RUSAGE_CMD" ]]; then
    cp "$local_dir/rusage" "$out.rusage" 2> /dev/null || : > "$out.rusage"
else
    rm -f "$out.rusage"
fi
if [[ -s "$FAILED" ]]; then
    cp "$FAILED" "$out.failed"
    echo "$(wc -l < "$FAILED") jobs failed, see $out.failed" >&2
else
    rm -f "$out.failed"
fi
