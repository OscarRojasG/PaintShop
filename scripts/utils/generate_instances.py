"""Generates paint shop instances (.mix) with the procedure of Stappert et al. (2026):

  - demand plan, drawn from a multinomial distribution (uniform, exponential decay p_i ~ a^i, or linear decay
    p_i = p_0 - i * a) in one of two ways (--demand):
      plain:   the N cars are drawn from the distribution (a color may be absent);
      min-one: every color appears once and the other N - C cars are drawn (as in the replication package of
               Stappert, Lutz, Goby and Neumann, C&IE 2026).
    The benchmark uses `plain` for the main and rectangular sets and `min-one` for the initially filled and
    imbalanced sets (inferred from the dispersion of the color counts and from the absent colors; see
    instances/validation/SOURCE.md);
  - input sequence: the demand plan, randomly shuffled;
  - initial buffer (optional): every slot filled with colors drawn uniformly (lanes of equal capacity only).

Usage examples (from the repository root):
  python scripts/utils/generate_instances.py --colors 10 --lanes 4 --capacity 4 --length 1000 --count 10 \
      --demand plain --out instances/scalability/quadratic_buffer --seed 2
  python scripts/utils/generate_instances.py --colors 15 --lanes 6 --capacity 6 --length 1000 --count 10 \
      --distribution exponential-decay --parameter 0.8 --out instances/scalability/exponential --seed 2

File names follow the benchmark: instance_<colors>_<lanes>_<length>_<index>.mix for square buffers
(lanes = capacity) and instance_<colors>_<lanes>x<capacity>_<length>_<index>.mix otherwise.
"""
import argparse
import os

import numpy as np


def color_probabilities(colors, distribution, parameter):
    if distribution == "uniform":
        return np.full(colors, 1 / colors)
    if distribution == "exponential-decay":
        p = parameter ** np.arange(colors)
        return p / p.sum()
    if distribution == "linear-decay":
        p0 = 1 / colors + parameter * (colors - 1) / 2  # so that the probabilities sum to 1
        p = p0 - parameter * np.arange(colors)
        if (p <= 0).any():
            raise ValueError("linear decay too steep for this number of colors")
        return p
    raise ValueError(f"unknown distribution {distribution}")


def generate(rng, colors, lanes, capacity, length, distribution, parameter, initial_buffer, demand_mode="min-one"):
    p = color_probabilities(colors, distribution, parameter)
    if demand_mode == "plain":
        demand = rng.multinomial(length, p)
    elif demand_mode == "min-one":
        demand = rng.multinomial(length - colors, p) + 1
    else:
        raise ValueError(f"unknown demand mode {demand_mode}")
    sequence = np.repeat(np.arange(1, colors + 1), demand)
    rng.shuffle(sequence)
    lines = [demand, np.full(lanes, capacity), sequence]
    if initial_buffer:
        counts = rng.multinomial(lanes * capacity, np.full(colors, 1 / colors))
        buffer = np.repeat(np.arange(1, colors + 1), counts)
        rng.shuffle(buffer)
        lines += list(buffer.reshape(lanes, capacity))
    return "\n".join(" ".join(str(int(x)) for x in line) for line in lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--colors", type=int, required=True)
    ap.add_argument("--lanes", type=int, required=True)
    ap.add_argument("--capacity", type=int, required=True)
    ap.add_argument("--length", type=int, default=100, help="number of cars N")
    ap.add_argument("--count", type=int, default=10, help="number of instances")
    ap.add_argument("--distribution", default="uniform", choices=["uniform", "exponential-decay", "linear-decay"])
    ap.add_argument("--parameter", type=float, default=0.8, help="decay parameter (ignored for uniform)")
    ap.add_argument("--initial-buffer", action="store_true", help="fill the lanes initially")
    ap.add_argument("--demand", default="min-one", choices=["plain", "min-one"],
                    help="plain: N cars from the distribution; min-one: every color at least once")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True, help="output folder")
    a = ap.parse_args()
    if a.length < a.colors:
        ap.error("the length must be at least the number of colors")

    rng = np.random.default_rng(a.seed)
    os.makedirs(a.out, exist_ok=True)
    size = str(a.lanes) if a.lanes == a.capacity else f"{a.lanes}x{a.capacity}"
    for j in range(a.count):
        path = os.path.join(a.out, f"instance_{a.colors}_{size}_{a.length}_{j}.mix")
        if os.path.exists(path):
            raise SystemExit(f"refusing to overwrite {path}")
        with open(path, "w") as f:
            f.write(generate(rng, a.colors, a.lanes, a.capacity, a.length, a.distribution, a.parameter,
                             a.initial_buffer, a.demand))
        print(path)


if __name__ == "__main__":
    main()
