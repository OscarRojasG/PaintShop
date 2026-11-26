#!/usr/bin/env bash
# Simulated annealing over lane assignments.
#   tuning: two rounds on 6 instances, 60 s each
#   sa_60s: 60 s, seed 1, tuned configuration, main set
#   sa_time_matched: on each instance, the (rounded) time of the beam search with width 10k, seeds 1-5
# Times are wall clock: run with at most one process per physical core and nothing else on the machine.
source "$(dirname "$0")/common.sh"
TUNE=(10_3_100_1 10_5_100_1 15_5_100_1 15_6_100_1 10_8_100_1 15_8_100_1)
sa() { echo "sa $1 --time-limit $2 --decoder-width $3 --final-width 5000 --t0 $4 --tf $5 --seed ${6:-1}"; }

for i in "${TUNE[@]}"; do
    for t0 in 0.5 2; do for tf in 0.02 0.2; do for b in 20 50; do sa "$MAIN/instance_$i.mix" 60 $b $t0 $tf; done; done; done
done | run sa/sa_tuning_round1.txt

for i in "${TUNE[@]}"; do
    for c in "0.2 0.005 10" "0.2 0.005 20" "0.2 0.02 10" "0.2 0.02 20" "0.5 0.005 10" "0.5 0.005 20" "0.5 0.02 10" "1 0.005 10"; do
        set -- $c
        sa "$MAIN/instance_$i.mix" 60 "$3" "$1" "$2"
    done
done | run sa/sa_tuning_round2.txt

for f in $(instances "$MAIN"); do sa "$f" 60 10 0.5 0.01; done | run sa/sa_60s.txt

grep "beta=10000 guide=fragtr" experiments/beam_fragtr/beam_fragtr_quadratic.txt |
    sed -E 's/^(\S+) .* time=([0-9.]+).*/\1 \2/' |
    LC_ALL=C awk '{t = int($2 + 0.5); if (t < 1) t = 1; for (s = 1; s <= 5; s++) print $1, t, s}' |
    while read -r f t s; do sa "$f" "$t" 10 0.5 0.01 "$s"; done | run sa/sa_time_matched.txt
