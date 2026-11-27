#!/usr/bin/env bash
# Greedy heuristics of Stappert et al. (literal reimplementation, used for the calibration) on every set,
# and our pilot fill-rate greedy on the main set.
source "$(dirname "$0")/common.sh"

instances "$MAIN" | sed 's/^/greedy-paper /' | run greedy/greedy_paper_quadratic.csv
instances "${OTHER_SETS[@]}" | sed 's/^/greedy-paper /' | run greedy/greedy_paper_other_sets.csv
instances "$MAIN" | sed 's/^/greedy-fill /' | run greedy/greedy_fill_quadratic.csv
instances "${OTHER_SETS[@]}" | sed 's/^/greedy-fill /' | run greedy/greedy_fill_other_sets.csv
