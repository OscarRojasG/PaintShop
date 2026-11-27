"""Gap of the beam search to the exact optimum: 2x2 (exact 0-1 search) of the main set and 3x3 (A*) of every set.

Output: experiments/tables/optimality.txt
"""
from collections import defaultdict

from common import Report, instance_fields, load


def optima():
    """{instance path: optimal cost} from every exact run (0-1 search on 2x2, A* on 3x3)."""
    opt = {}
    for r in load("exact/exact_2x2.csv"):
        opt[r["instance"]] = int(r["cost"])
    for r in load("exact/astar_3x3.csv", decoder="full", optimal=1):
        opt[r["instance"]] = int(r["cost"])
    return opt


def main():
    opt = optima()
    runs = defaultdict(lambda: defaultdict(list))  # (guide, beta) -> {instance: costs over the seeds}
    for rel in ("beam/beam_quadratic.csv", "beam/beam_other_sets.csv"):
        for r in load(rel):
            runs[(r["guide"], int(r["beta"]))][r["instance"]].append(int(r["cost"]))

    out = Report("optimality.txt")
    out("Mean optimum and beam search gap, by group (only groups with all instances solved are complete). Beam search:")
    out("mean cost over the 5 seeds; #opt = runs that reach the optimum, over all seeds.")
    out(f"{'dataset':52s} {'group':7s} {'n':>3s} {'optimum':>8s} | " +
        " | ".join(f"{g} {b // 1000}k: mean gap #opt" for g, b in sorted(runs)))
    groups = defaultdict(list)
    for inst in opt:
        r = instance_fields(inst)
        groups[(r["dataset"], r["colors"], r["size"])].append(inst)
    for key in sorted(groups, key=lambda k: (k[0] != "quadratic_buffer", k[0], k[2], k[1])):
        insts = groups[key]
        so = sum(opt[i] for i in insts)
        cells = []
        for cfg in sorted(runs):
            d = runs[cfg]
            if all(i in d for i in insts):
                s = sum(sum(d[i]) / len(d[i]) for i in insts)
                n = sum(c == opt[i] for i in insts for c in d[i])
                m = sum(len(d[i]) for i in insts)
                cells.append(f"{s / len(insts):5.1f} {100 * (s - so) / so:4.1f}% {n:3d}/{m:<3d}")
            else:
                cells.append(" " * 21)
        ds, c, b = key
        out(f"{ds:52s} {c}_{b}x{b:<3s} {len(insts):3d} {so / len(insts):8.1f} | " + " | ".join(cells))
    out.save()

if __name__ == "__main__":
    main()
