#!/usr/bin/env bash
# Merges the parts of an experiment split with SHARD=k/n (run_jobs.sh) into one result file.
# Usage: scripts/experiments/merge_shards.sh <output.csv>   (reads <output.csv>.shard-*-of-n; refuses if one is missing)
set -euo pipefail
out=$1
parts=("$out".shard-*-of-*)
[[ -e "${parts[0]}" ]] || { echo "no parts of $out" >&2; exit 1; }
n=${parts[0]##*-of-}
for k in $(seq 1 "$n"); do
    [[ -s "$out.shard-$k-of-$n" ]] || { echo "missing part $k of $n of $out" >&2; exit 1; }
    [[ ! -s "$out.shard-$k-of-$n.failed" ]] || echo "warning: part $k has failed jobs ($out.shard-$k-of-$n.failed)" >&2
done
if [[ -s "$out" && "${OVERWRITE:-0}" != "1" ]]; then
    echo "refusing to overwrite $out (set OVERWRITE=1)" >&2
    exit 1
fi
{ head -1 "$out.shard-1-of-$n"; for k in $(seq 1 "$n"); do tail -n +2 "$out.shard-$k-of-$n"; done; } > "$out"
rm -f "$out".shard-*-of-"$n"
echo "$(($(wc -l < "$out") - 1)) rows -> $out"
