#!/usr/bin/env bash
# Runs a list of jobs in parallel and appends one result line per job to an output file.
#
# Usage: scripts/experiments/run_jobs.sh <jobs_file> <output_file>
#   Each line of <jobs_file> holds the arguments of one call to the paintshop binary, e.g.
#     beam instances/stappert2026/quadratic_buffer/instance_10_3_100_0.mix --beta 1000 --guide fragtr
#
# Environment variables:
#   JOBS       parallel processes (default: half of the cores)
#   TIMEOUT    time limit per job, e.g. 30m (default: none)
#   MEMORY_KB  virtual memory limit per job in KB (default: none)
#   OVERWRITE  set to 1 to replace an existing output file (default: refuse, to protect the reported results)
#
# Note: lines are appended by concurrent processes on a local disk. Do not point several machines at the same
# output file on a shared file system: concurrent appends there can overwrite each other.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BIN="${BIN:-$ROOT/build/paintshop}"
JOBS="${JOBS:-$(( ($(nproc) + 1) / 2 ))}"
TIMEOUT="${TIMEOUT:-0}"
MEMORY_KB="${MEMORY_KB:-unlimited}"

jobs_file="$(realpath "$1")"
out="$2"
cd "$ROOT"
if [[ ! -x "$BIN" ]]; then
    echo "paintshop binary not found at $BIN (build it first, see README)" >&2
    exit 1
fi
if [[ -s "$out" && "${OVERWRITE:-0}" != "1" ]]; then
    echo "refusing to overwrite $out (set OVERWRITE=1 or write somewhere else)" >&2
    exit 1
fi
mkdir -p "$(dirname "$out")"
: > "$out"
echo "running $(wc -l < "$jobs_file") jobs with $JOBS processes -> $out"
export BIN TIMEOUT MEMORY_KB
xargs -P "$JOBS" -L1 -a "$jobs_file" bash -c '
    ulimit -v "$MEMORY_KB"
    timeout "$TIMEOUT" "$BIN" "$@" 2>/dev/null || echo "$2 $1 status=failed"
' _ >> "$out"
