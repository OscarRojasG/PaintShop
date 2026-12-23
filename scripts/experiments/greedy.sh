#!/usr/bin/env bash
# Greedy heuristics of Stappert et al. (literal reimplementation) on every set. Their costs recover
# the absolute group means of the published results (scripts/paper/paper_data.py).
source "$(dirname "$0")/common.sh"

instances "$MAIN" | sed 's/^/greedy-paper /' | run greedy/greedy_paper_quadratic.csv
instances "${OTHER_SETS[@]}" | sed 's/^/greedy-paper /' | run greedy/greedy_paper_other_sets.csv
