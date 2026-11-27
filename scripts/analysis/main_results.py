"""Main table: the selected beam search (bound of the guide, transition weight and tie-break chosen on the validation
set; $BEAM in scripts/experiments/common.sh) with widths 1k and 10k on the main set, against the best results of the
paper at 5 min and 10 h (implied values, see calibration.py). Costs and times are means over the 5 seeds of the random
tie-break; times follow the timing protocol (CPU time, one process per machine).

Output: experiments/tables/main_results.txt
"""
from collections import defaultdict

from calibration import implied_values
from common import MAIN_GROUPS, Report, label, load
from paper_data import TABLE_F2_RL


def rounded(x):
    # The reported table used the calibration values rounded to 0.1 (as printed in calibration.txt).
    return float(f"{x:.1f}")


def main():
    beam = load("beam/beam_quadratic.csv")
    assert all(r["valid"] == "1" for r in beam)
    conf = {(r["guide"], r["tr_weight"], r["tie_break"].split(":")[0]) for r in beam}
    imp = implied_values()

    def mean(g, beta, field="cost", cast=int, seed=None):
        v = [cast(r[field]) for r in beam if (r["colors"], int(r["size"])) == g and r["beta"] == beta
             and (seed is None or r["tie_break"] == seed)]
        return sum(v) / len(v)

    seeds = sorted({r["tie_break"] for r in beam})
    out = Report("main_results.txt")
    out(f"Beam search {sorted(conf)}, mean over {len(seeds)} seeds; sums of the group means.")
    out("group    | best_paper5m  RL5m  best_10h |  BS1k   t1k  |  BS10k   t10k")
    s = defaultdict(float)
    for j, g in enumerate(MAIN_GROUPS):
        best5 = (rounded(imp[g]["best_greedy"]) + rounded(imp[g]["best_fill"])) / 2
        rl = rounded(imp[g]["rl"])
        best10 = rl / (1 + TABLE_F2_RL[j] / 100)
        b1, b10 = mean(g, "1000"), mean(g, "10000")
        t1, t10 = mean(g, "1000", "time", float), mean(g, "10000", "time", float)
        out(f"{label(g)}   |   {best5:6.1f}     {rl:6.1f}  {best10:6.1f}   | {b1:6.1f} {t1:5.1f}s | {b10:6.1f} {t10:6.1f}s")
        for k, v in (("best5", best5), ("rl", rl), ("best10", best10), ("b1", b1), ("b10", b10)):
            s[k] += v
    out(f"sums: best5m {s['best5']:.1f}  RL5m {s['rl']:.1f}  best10h {s['best10']:.1f} | BS1k {s['b1']:.1f}  "
        f"BS10k {s['b10']:.1f}")
    out(f"BS10k vs best of the paper with 10 h: {100 * (s['b10'] - s['best10']) / s['best10']:+.1f}%")
    for beta in ("1000", "10000"):
        per_seed = [sum(mean(g, beta, seed=sd) for g in MAIN_GROUPS) for sd in seeds]
        out(f"width {beta}: sum per seed " + ", ".join(f"{x:.1f}" for x in per_seed))
    out.save()


if __name__ == "__main__":
    main()
