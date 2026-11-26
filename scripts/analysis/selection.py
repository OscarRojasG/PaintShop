"""Selection of the configuration of every method on the validation set. Each rule was fixed before running the
validation experiments: the configuration with the lowest total cost (sum over the validation runs).

  - Beam search (beam_tuning.sh tune): bound of the guide, weight of the transitions and tie-break rule, over every
    validation run (width 1k on the four sets, width 10k on the main set). The random tie-break is one rule; its cost
    is the mean over its 5 seeds (the reported runs use seed 1, fixed beforehand, not the best seed). The best
    configuration overall is the proposed method; the best one of each bound is used by the ablation of the guide.
  - Simulated annealing (sa.sh tune): t0, tf and decoder width; the cost of a configuration is the mean over its
    5 seeds.
  - Epping's DP (epping.sh validation): end-state rule and window.

The selected configurations are then set in the experiment scripts (and the beam search default) and used on the
benchmark.

Output: experiments/tables/selection.txt
"""
import os
from collections import defaultdict

from common import EXPERIMENTS, Report, load


def tie_break_rule(r):
    """Tie-break rule of a run; the seeds of the random tie-break form one rule."""
    return "random" if r["tie_break"].startswith("random:") else r["tie_break"]


def ranking(rows, config):
    """Configurations sorted by total cost; a configuration with several runs per instance (the seeds of the random
    tie-break or of the SA) gets the mean total over them."""
    total, count, insts = defaultdict(int), defaultdict(int), defaultdict(set)
    for r in rows:
        assert r["valid"] == "1", r["instance"]
        c = config(r)
        total[c] += int(r["cost"])
        count[c] += 1
        insts[c].add((r["instance"], r.get("beta")))
    n = {len(v) for v in insts.values()}
    assert len(n) == 1, "configurations evaluated on different instances"
    mean = {c: total[c] * len(insts[c]) / count[c] for c in total}
    # Exact ties are equivalent configurations (e.g. two weights that give the same order); they are listed in a fixed
    # order so that the report is deterministic.
    return sorted(mean.items(), key=lambda kv: (kv[1], str(kv[0])))


def section(out, title, files, config, rows_filter=None, top=None):
    out()
    out(f"== {title} ==")
    if not all(os.path.exists(os.path.join(EXPERIMENTS, f)) for f in files):
        out("not run yet")
        return
    rows = [r for f in files for r in load(f) if rows_filter is None or rows_filter(r)]
    rank = ranking(rows, config)
    best = rank[0][1]
    for c, t in rank[:top]:
        out(f"{str(c):40s} {t:10.1f} {100 * (t - best) / best:+7.2f}%")
    out(f"selected: {rank[0][0]}")


def main():
    out = Report("selection.txt")
    out("Configurations selected on the validation set (lowest total cost; rules fixed before running).")
    beam = ["beam_tuning/validation_b1000_all_sets.csv", "beam_tuning/validation_b10000_quadratic.csv",
            "beam_tuning/validation_b1000_all_sets_ext.csv", "beam_tuning/validation_b10000_quadratic_ext.csv"]
    config = lambda r: (r["guide"], r["tr_weight"], tie_break_rule(r))  # noqa: E731
    section(out, "Beam search (bound, transition weight, tie-break)", beam, config, top=15)
    for g in ("none", "lb", "frag"):
        section(out, f"Beam search, bound {g} (ablation)", beam, config, rows_filter=lambda r, g=g: r["guide"] == g,
                top=5)
    section(out, "Simulated annealing (t0, tf, decoder width)", ["sa/validation_tuning.csv"],
            lambda r: (r["t0"], r["tf"], r["decoder_width"]))
    section(out, "Epping's DP (end-state rule, window)", ["epping/validation_epping_quadratic.csv"],
            lambda r: (r["select"], r["window"]))
    out.save()


if __name__ == "__main__":
    main()
