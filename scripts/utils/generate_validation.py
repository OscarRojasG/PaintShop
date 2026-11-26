"""Generates the validation set (instances/validation/): the same four sets, groups and number of instances as the
benchmark of Stappert et al. (790 instances, N = 100), drawn with the same procedure (generate_instances.py) and fixed
seeds. It is used to choose the configuration of the methods (e.g. the tie-break rule of the beam search) without
looking at the benchmark.

Usage: python scripts/utils/generate_validation.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_instances import generate  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import settings  # noqa: E402

OUT = str(settings.INSTANCES_DIR / "validation")
SQUARE = [(5, b) for b in range(2, 5)] + [(10, b) for b in range(2, 9)] + [(15, b) for b in range(2, 9)]
RECTANGULAR = [(4, 5), (4, 6), (4, 8), (5, 6), (5, 7), (5, 8), (5, 10), (6, 4), (6, 10), (7, 8), (8, 10)]
LINEAR = {5: 0.08, 10: 0.02, 15: 0.008}  # decay rates of the benchmark (folder names)


def sets():
    """(folder, colors, lanes, capacity, distribution, parameter, initial buffer, demand mode) of every group.
    Demand mode as in the benchmark (see instances/validation/SOURCE.md)."""
    for c, b in SQUARE:
        yield "quadratic_buffer", c, b, b, "uniform", 1, False, "plain"
    for c, b in SQUARE:
        yield "initially_filled_buffer", c, b, b, "uniform", 1, True, "min-one"
    for c, b in SQUARE:
        yield ("imbalanced_color_distributions/exponential-decay_0.8", c, b, b, "exponential-decay", 0.8, False,
               "min-one")
    for c, b in SQUARE:
        yield (f"imbalanced_color_distributions/linear-decay_{LINEAR[c]}", c, b, b, "linear-decay", LINEAR[c], False,
               "min-one")
    for lanes, cap in RECTANGULAR:
        yield "rectangular_buffer", 10, lanes, cap, "uniform", 1, False, "plain"


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"{OUT} already exists")
    # One independent random stream per group, from a fixed root seed.
    groups = list(sets())
    streams = np.random.SeedSequence(20261126).spawn(len(groups))
    for (folder, c, lanes, cap, dist, param, init, demand), ss in zip(groups, streams):
        rng = np.random.default_rng(ss)
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        size = str(lanes) if lanes == cap else f"{lanes}x{cap}"
        for j in range(10):
            path = os.path.join(OUT, folder, f"instance_{c}_{size}_100_{j}.mix")
            with open(path, "w") as f:
                f.write(generate(rng, c, lanes, cap, 100, dist, param, init, demand))
    print(f"{10 * len(groups)} instances in {OUT}")


if __name__ == "__main__":
    main()
