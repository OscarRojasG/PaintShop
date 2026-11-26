"""Ablation of the tie-break rule of the beam search (guides fragtr and lbtr).

For each guide, width and instance set: total cost (sum over instances) of every deterministic rule, and the mean and
range of the random tie-break over its seeds (the effect of ties by chance). Each deterministic rule is compared with
the best one by a paired Wilcoxon signed-rank test over the instances, with Holm correction.

The rule of each guide is selected on the validation set by scripts/analysis/selection.py (lowest total cost over all
runs of the guide; the random tie-break counts as one rule, with the mean over its seeds). The benchmark runs only
show the sensitivity of the reported results to the tie-break.

Usage: python tie_break.py validation|benchmark      Output: experiments/tables/tie_break_<split>.txt
"""
import sys
from collections import defaultdict

from scipy.stats import wilcoxon

from common import Report, load

DETERMINISTIC = ["progress", "key", "generation", "fill", "cost-low", "cost-high"]
SETS = ["quadratic_buffer", "initially_filled_buffer", "imbalanced_color_distributions", "rectangular_buffer"]


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    m, adj, run = len(pvalues), [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvalues[i]))
        adj[i] = run
    return adj


def costs(rows):
    # Only costs: the runs of this ablation do not follow the timing protocol, so their times are not comparable.
    cost = defaultdict(dict)
    for r in rows:
        assert r["valid"] == "1", r["instance"]
        cost[r["tie_break"]][r["instance"]] = int(r["cost"])
    return cost


def block(out, rows, title):
    cost = costs(rows)
    insts = sorted(cost["progress"])
    seeds = sorted(t for t in cost if t.startswith("random:"))
    rnd = [sum(cost[s][i] for i in insts) for s in seeds]
    total = {t: sum(cost[t][i] for i in insts) for t in DETERMINISTIC}
    best = min(DETERMINISTIC, key=lambda t: total[t])
    pv = []
    for t in DETERMINISTIC:
        d = [cost[t][i] - cost[best][i] for i in insts]
        pv.append(wilcoxon(d, zero_method="wilcox").pvalue if any(d) else 1.0)
    adj = holm(pv)
    out()
    out(f"== {title}: {len(insts)} instances ==")
    out(f"random tie-break ({len(seeds)} seeds): mean {sum(rnd) / len(rnd):.1f}, range {min(rnd)}-{max(rnd)}")
    out(f"{'rule':12s} {'total':>7s} {'vs best':>8s} {'better/equal/worse vs best':>27s} {'p_Holm':>7s}")
    for t, p in zip(DETERMINISTIC, adj):
        d = [cost[t][i] - cost[best][i] for i in insts]
        cmp = f"{sum(x < 0 for x in d)}/{sum(x == 0 for x in d)}/{sum(x > 0 for x in d)}"
        out(f"{t:12s} {total[t]:7d} {100 * (total[t] - total[best]) / total[best]:+7.2f}% {cmp:>27s} {p:7.3f}")


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "validation"
    out = Report(f"tie_break_{split}.txt")
    out(f"Tie-break ablation of the beam search ({split} set). Total = sum of color changes over the instances.")
    frag1k = load(f"tie_break/{split}_fragtr_b1000_all_sets.csv")
    frag_main = load(f"tie_break/{split}_fragtr_quadratic.csv")
    lbtr_main = load(f"tie_break/{split}_lbtr_quadratic.csv")
    for s in SETS:
        block(out, [r for r in frag1k if r["dataset"].startswith(s)], f"fragtr, width 1k, {s}")
    block(out, frag1k, "fragtr, width 1k, all sets")
    block(out, frag_main, "fragtr, width 10k, quadratic_buffer")
    for beta in ("1000", "10000"):
        block(out, [r for r in lbtr_main if r["beta"] == beta], f"lbtr, width {beta}, quadratic_buffer")
    out.save()


if __name__ == "__main__":
    main()
