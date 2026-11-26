#!/usr/bin/env bash
# Large neighborhood search (beam search start + windows repaired by a beam search).
#   tuning: window length x repair width, 30 s, on the 6 tuning instances of the SA (two rounds)
#   lns_60s: 60 s, seed 1, tuned configuration, main set
# Usage: scripts/experiments/lns.sh [tuning]
# Times are wall clock: run with at most one process per physical core and nothing else on the machine.
source "$(dirname "$0")/common.sh"
TUNE=(10_3_100_1 10_5_100_1 15_5_100_1 15_6_100_1 10_8_100_1 15_8_100_1)
lns() { echo "lns $1 --time-limit $2 --window-min $3 --window-max $4 --repair-width $5 --seed ${6:-1}"; }

if [[ "${1:-}" == "tuning" ]]; then
    for i in "${TUNE[@]}"; do
        for w in "6 20" "10 40" "20 60"; do for b in 100 300 1000; do
            set -- $w
            lns "$MAIN/instance_$i.mix" 30 "$1" "$2" "$b"
        done; done
    done | run lns/lns_tuning.txt
    for i in "${TUNE[@]}"; do
        for w in "20 60" "40 100" "60 150"; do for b in 30 100; do
            set -- $w
            lns "$MAIN/instance_$i.mix" 30 "$1" "$2" "$b"
        done; done
    done | run lns/lns_tuning_round2.txt
    exit 0
fi

# Tuned configuration (lns_tuning*.txt): windows of 20-60 decisions, repair width 100.
LNS_WMIN="${LNS_WMIN:-20}"; LNS_WMAX="${LNS_WMAX:-60}"; LNS_WIDTH="${LNS_WIDTH:-100}"
for f in $(instances "$MAIN"); do lns "$f" 60 "$LNS_WMIN" "$LNS_WMAX" "$LNS_WIDTH"; done | run lns/lns_60s.txt
