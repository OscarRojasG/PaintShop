"""Main table: beam search with the fragmentation guide (fragtr) and with the remaining-colors guide (lbtr), widths
1k and 10k, against the best results of the paper at 5 min and 10 h (implied values, see calibration.py).

Output: experiments/tables/main_results.txt
"""
import statistics as st

from calibration import implied_values
from common import MAIN_GROUPS, Report, label, load
from paper_data import TABLE_F2_RL


def rounded(x):
    # The reported table used the calibration values rounded to 0.1 (as printed in calibration.txt).
    return float(f"{x:.1f}")


def main():
    lbtr = load("beam_lbtr/beam_lbtr_quadratic.txt")
    frag = load("beam_fragtr/beam_fragtr_quadratic.txt")
    imp = implied_values()

    def mean(recs, g, beta, field="cost", cast=int):
        return st.mean(cast(r[field]) for r in recs if (r["colors"], int(r["size"])) == g and r["beta"] == beta)

    out = Report("main_results.txt")
    out("group    | best_paper5m  RL5m  best_10h | lbtr1k lbtr10k | frag1k frag10k  t_frag10k")
    s = dict(b10=0, l1=0, l10=0, f1=0, f10=0)
    for j, g in enumerate(MAIN_GROUPS):
        best5 = (rounded(imp[g]["best_greedy"]) + rounded(imp[g]["best_fill"])) / 2
        rl = rounded(imp[g]["rl"])
        best10 = rl / (1 + TABLE_F2_RL[j] / 100)
        a = [mean(lbtr, g, b) for b in ("1000", "10000")]
        f = [mean(frag, g, b) for b in ("1000", "10000")]
        t = mean(frag, g, "10000", "time", float)
        out(f"{label(g)}   |   {best5:6.1f}     {rl:6.1f}  {best10:6.1f}   | {a[0]:6.1f} {a[1]:6.1f}  | "
            f"{f[0]:6.1f} {f[1]:6.1f}   {t:6.1f}s")
        s["b10"] += best10
        s["l1"] += a[0]
        s["l10"] += a[1]
        s["f1"] += f[0]
        s["f10"] += f[1]
    out("sums: best10h %.1f | lbtr1k %.1f lbtr10k %.1f | frag1k %.1f frag10k %.1f"
        % (s["b10"], s["l1"], s["l10"], s["f1"], s["f10"]))
    out.save()


if __name__ == "__main__":
    main()
