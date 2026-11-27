"""Per-instance comparison with the results published by Lutz, Stappert et al. (C&IE 2025) in their replication
package (figshare, doi 10.6084/m9.figshare.33098051, CC BY 4.0; copied in experiments/literature/lutz2025/).

Their values are rewards (1 per car that leaves without a color change), so color changes = 100 - value for the main
set (no initial buffer). The SA column is a group mean, not a per-instance value. Rows of each group are instances
0..9 in order.

Output: experiments/tables/literature_comparison.txt
"""
import csv
import os
from collections import Counter, defaultdict

from common import EXPERIMENTS, MAIN_GROUPS, Report, instance_fields, label, load, seed_mean
from optimality import optima

COLUMNS = {"inv_gr_ft_gs": "RL (all masks)", "Greedy": "greedy", "gurobi_reward": "Gurobi"}


def main():
    path = os.path.join(EXPERIMENTS, "literature", "lutz2025", "ps_results_per_instance.csv")
    G = defaultdict(list)
    for r in csv.DictReader(open(path)):
        G[(int(r["num_of_colors"]), int(r["buffer_size"]))].append(r)
    opt = {(r["colors"], int(r["size"]), r["index"]): o
           for inst, o in optima().items() for r in [instance_fields(inst)] if r["dataset"] == "quadratic_buffer"}
    beam = seed_mean(load("beam/beam_quadratic.csv", beta=10000),
                     key=lambda r: (r["colors"], int(r["size"]), r["index"]))  # mean over the 5 seeds

    below, checked, beat, n = 0, 0, Counter(), 0
    out = Report("literature_comparison.txt")
    out(f"{'group':8s} " + " ".join(f"{v:>15s}" for v in COLUMNS.values()) + f" {'beam10k':>8s} {'optimum':>8s}")
    for g in MAIN_GROUPS:
        rows = G[g]
        means = {c: sum(100 - float(r[c]) for r in rows) / len(rows) for c in COLUMNS}
        for k, r in enumerate(rows):
            for c in COLUMNS:
                changes = 100 - float(r[c])
                if (g[0], g[1], k) in opt:
                    checked += 1
                    below += changes < opt[(g[0], g[1], k)]
                beat[c] += beam[(g[0], g[1], k)] < changes
            n += 1
        o = [opt[(g[0], g[1], k)] for k in range(10) if (g[0], g[1], k) in opt]
        ostr = f"{sum(o) / len(o):8.1f}" if len(o) == 10 else f"{'-':>8s}"
        b = sum(beam[(g[0], g[1], k)] for k in range(10)) / 10
        out(f"{label(g):8s} " + " ".join(f"{means[c]:15.1f}" for c in COLUMNS) + f" {b:8.1f} {ostr}")
    out()
    out(f"Their values below a proven optimum: {below} of {checked} comparisons.")
    out("Instances where the beam search (10k, mean over seeds) is better: "
        + ", ".join(f"{COLUMNS[c]} {beat[c]}/{n}" for c in COLUMNS))
    out.save()

if __name__ == "__main__":
    main()
