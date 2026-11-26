#!/usr/bin/env bash
# Rolling-horizon DP adapted from Epping (2004): both end-state rules, windows 4, 6 and 8, 50000 states per window.
source "$(dirname "$0")/common.sh"

for f in $(instances "$MAIN"); do
    for sel in cost bound; do
        for w in 4 6 8; do echo "epping $f --select $sel --window $w --max-states 50000"; done
    done
done | TIMEOUT=30m run epping/epping_quadratic.txt
