"""Beam search (fragtr, widths 1k and 10k) on the other instance sets, against the best of the paper at 5 min
(implied from Tables F.3-F.5 and Table 6).

Output: experiments/tables/other_sets.txt
"""
import statistics as st
from collections import defaultdict

from common import MAIN_GROUPS, Report, load
from paper_data import EXPONENTIAL_FOLDER, LINEAR_FOLDER, OTHER_SETS, RECTANGULAR, RECTANGULAR_SIZES


def main():
    greedy = load("greedy/greedy_paper_other_sets.txt")
    beam = load("beam_fragtr/beam_fragtr_other_sets.txt")
    bad = sum(r["valid_greedy"] != "1" or r["valid_fill"] != "1" for r in greedy) + sum(r["valid"] != "1" for r in beam)
    G, F = defaultdict(dict), defaultdict(dict)
    B, T = defaultdict(lambda: defaultdict(dict)), defaultdict(list)
    for r in greedy:
        key = (r["dataset"], r["colors"], r["size"])
        G[key][r["index"]] = int(r["greedy"])
        F[key][r["index"]] = int(r["greedy_fill"])
    for r in beam:
        key = (r["dataset"], r["colors"], r["size"])
        B[key][int(r["beta"])][r["index"]] = int(r["cost"])
        T[(key, int(r["beta"]))].append(float(r["time"]))

    out = Report("other_sets.txt")
    out(f"invalid solutions: {bad}")

    def report(name, keys, tab, labels):
        out()
        out(f"== {name} ==  M = best of the paper (5 min) implied by both greedies; RL and SA = M*(1+ARPD)")
        out(f"{'group':9s} {'M(gre)':>7s} {'M(fill)':>7s} {'RL':>6s} {'SA':>6s} | {'BS1k':>6s} {'BS10k':>6s}  t10k")
        s = dict(M=0, b10=0, rl=0, w=0, n=0)
        for j, (key, lab) in enumerate(zip(keys, labels)):
            if key not in G or len(G[key]) < 10:
                continue
            mg = st.mean(G[key].values()) / (1 + tab[0][j] / 100)
            mf = st.mean(F[key].values()) / (1 + tab[1][j] / 100)
            m = (mg + mf) / 2
            b1, b10 = st.mean(B[key][1000].values()), st.mean(B[key][10000].values())
            rl, sa = m * (1 + tab[2][j] / 100), m * (1 + tab[3][j] / 100)
            out(f"{lab:9s} {mg:7.1f} {mf:7.1f} {rl:6.1f} {sa:6.1f} | {b1:6.1f} {b10:6.1f}  "
                f"{st.mean(T[(key, 10000)]):5.1f}s")
            s["M"] += m
            s["b10"] += b10
            s["rl"] += rl
            s["w"] += b10 < m - 0.05
            s["n"] += 1
        out(f"sum: best paper {s['M']:.1f}  RL {s['rl']:.1f}  BS10k {s['b10']:.1f}  | "
            f"BS10k wins in {s['w']} of {s['n']} groups")

    labels = [f"{c}_{b}x{b}" for c, b in MAIN_GROUPS]
    report("Initially filled buffer (Table F.3)",
           [("initially_filled_buffer", c, str(b)) for c, b in MAIN_GROUPS], OTHER_SETS["initially_filled_buffer"],
           labels)
    report("Imbalanced colors, exponential (Table F.4)",
           [(EXPONENTIAL_FOLDER, c, str(b)) for c, b in MAIN_GROUPS], OTHER_SETS["exponential"], labels)
    report("Imbalanced colors, linear (Table F.5)",
           [(LINEAR_FOLDER[c], c, str(b)) for c, b in MAIN_GROUPS], OTHER_SETS["linear"], labels)
    report("Rectangular buffers, 10 colors (Table 6)",
           [("rectangular_buffer", 10, r) for r in RECTANGULAR_SIZES], RECTANGULAR,
           ["10_" + r for r in RECTANGULAR_SIZES])
    out.save()


if __name__ == "__main__":
    main()
