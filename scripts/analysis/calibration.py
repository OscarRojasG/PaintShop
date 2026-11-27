"""Recovers the absolute group means of Stappert et al. (5 min) from their ARPD (Table F.1) and our reimplementation
of their greedy heuristics, and compares them with the selected beam search (mean over 5 seeds) and the exact optima.

Output: experiments/tables/calibration.txt
"""
import statistics as st

from common import MAIN_GROUPS, Report, instance_fields, label, load
from optimality import optima
from paper_data import TABLE_F1, TABLE_H1_RL_8X8


def implied_values():
    """{group: dict(best_greedy, best_fill, best, rl, rl_det, sa)} implied for the 5-min runs of the paper."""
    greedy = load("greedy/greedy_paper_quadratic.csv")
    out = {}
    for j, g in enumerate(MAIN_GROUPS):
        rs = [r for r in greedy if (r["colors"], int(r["size"])) == g]
        mg = st.mean(int(r["greedy"]) for r in rs) / (1 + TABLE_F1["greedy"][j] / 100)
        mf = st.mean(int(r["greedy_fill"]) for r in rs) / (1 + TABLE_F1["fill"][j] / 100)
        m = (mg + mf) / 2
        out[g] = dict(best_greedy=mg, best_fill=mf, best=m, rl=m * (1 + TABLE_F1["rl"][j] / 100),
                      rl_det=m * (1 + TABLE_F1["rl_det"][j] / 100), sa=m * (1 + TABLE_F1["sa"][j] / 100))
    return out


def main():
    beam = load("beam/beam_quadratic.csv")
    opt = {(r["colors"], int(r["size"]), r["index"]): o for inst, o in optima().items()
           for r in [instance_fields(inst)] if r["dataset"] == "quadratic_buffer"}
    imp = implied_values()
    out = Report("calibration.txt")
    out("Best of the paper (5 min) implied by each greedy: M = mean_greedy / (1 + ARPD).  RL = M * (1 + ARPD_RL).")
    out(f"{'group':8s} {'M(gre)':>7s} {'M(fill)':>7s} | {'RLsamp':>7s} {'RLdet':>6s} {'SA':>6s} | "
        f"{'BS1k':>6s} {'BS10k':>6s} {'optimum':>7s}")
    for g in MAIN_GROUPS:
        v = imp[g]
        b = {beta: st.mean(int(r["cost"]) for r in beam if (r["colors"], int(r["size"])) == g and r["beta"] == beta)
             for beta in ("1000", "10000")}
        ex = [opt[(g[0], g[1], i)] for i in range(10) if (g[0], g[1], i) in opt]
        exs = f"{st.mean(ex):6.1f}({len(ex)})" if ex else "      -"
        out(f"{label(g):8s} {v['best_greedy']:7.1f} {v['best_fill']:7.1f} | {v['rl']:7.1f} {v['rl_det']:6.1f} "
            f"{v['sa']:6.1f} | {b['1000']:6.1f} {b['10000']:6.1f} {exs}")
    out()
    out("Absolute anchor (Table H.1, RL 10M steps, 8x8): 10 colors %.1f; 15 colors %.1f."
        % (TABLE_H1_RL_8X8[10], TABLE_H1_RL_8X8[15]))
    out.save()


if __name__ == "__main__":
    main()
