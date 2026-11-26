"""Simulated annealing (complete representation) against the beam search (fragtr) on the main set:
  sa_60s.txt          SA 60 s, seed 1, vs beam 1k / 10k (counts of wins, ties, losses)
  sa_60s_wilcoxon.txt same runs, Wilcoxon signed-rank test per group (no multiple-comparison correction)
  sa_time_matched.txt SA with the time of the beam 10k on each instance, 5 seeds; Wilcoxon on the seed mean with
                      Holm correction over the 17 groups. This is the comparison used in the report.
"""
from collections import Counter, defaultdict

from scipy.stats import wilcoxon

from common import MAIN_GROUPS, Report, label, load


def beam(beta):
    return {(r["colors"], int(r["size"]), r["index"]): r
            for r in load("beam_fragtr/beam_fragtr_quadratic.txt", beta=beta)}


def sa_60s():
    sa = {(r["colors"], int(r["size"]), r["index"]): int(r["cost"]) for r in load("sa/sa_60s.txt")}
    b1 = {k: int(r["cost"]) for k, r in beam(1000).items()}
    b10 = {k: int(r["cost"]) for k, r in beam(10000).items()}
    out = Report("sa_60s.txt")
    out("group     beam1k beam10k  SA60  min(b10k,SA)  SA wins/ties/losses vs b10k")
    tot, W = Counter(), [0, 0, 0]
    for g in MAIN_GROUPS:
        gk = [k for k in sa if k[:2] == g]
        n = len(gk)
        v1, v10, vs = (sum(d[k] for k in gk) / n for d in (b1, b10, sa))
        mn = sum(min(b10[k], sa[k]) for k in gk) / n
        w = [sum(sa[k] < b10[k] for k in gk), sum(sa[k] == b10[k] for k in gk), sum(sa[k] > b10[k] for k in gk)]
        W = [x + y for x, y in zip(W, w)]
        tot.update({"b1": v1, "b10": v10, "sa": vs, "mn": mn})
        out(f"{label(g):>6s}  {v1:7.1f} {v10:7.1f} {vs:6.1f} {mn:8.1f}       {w[0]}/{w[1]}/{w[2]}")
    out(f"SUM       {tot['b1']:7.1f} {tot['b10']:7.1f} {tot['sa']:6.1f} {tot['mn']:8.1f}       {W[0]}/{W[1]}/{W[2]}")
    out.save()

    out = Report("sa_60s_wilcoxon.txt")
    out("group    beam10k  SA60  diff(SA-beam)  w/t/l(SA)  p_Wilcoxon  t_beam  recommendation (alpha=0.05)")
    b10r = beam(10000)
    for g in MAIN_GROUPS:
        gk = sorted(k for k in sa if k[:2] == g)
        b = [b10[k] for k in gk]
        s = [sa[k] for k in gk]
        d = [x - y for x, y in zip(s, b)]
        nz = [x for x in d if x != 0]
        if nz:
            method = "exact" if len(set(map(abs, nz))) == len(nz) else "approx"
            p = wilcoxon(s, b, zero_method="wilcox", method=method).pvalue
        else:
            p = 1.0
        rec = "beam" if p < 0.05 and sum(d) > 0 else ("SA" if p < 0.05 and sum(d) < 0 else "no difference")
        tb = sum(float(b10r[k]["time"]) for k in gk) / len(gk)
        out(f"{label(g):>6s}  {sum(b) / 10:7.1f} {sum(s) / 10:6.1f}   {sum(d) / 10:+6.1f}      "
            f"{sum(x < 0 for x in d)}/{sum(x == 0 for x in d)}/{sum(x > 0 for x in d)}     {p:7.3f}    {tb:5.0f}s  {rec}")
    out.save()


def holm(pvalues):
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    m, adj, run = len(pvalues), [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvalues[i]))
        adj[i] = run
    return adj


def sa_time_matched():
    SA = defaultdict(list)
    for r in load("sa/sa_time_matched.txt"):
        SA[(r["colors"], int(r["size"]), r["index"])].append(int(r["cost"]))
    B = {k: int(r["cost"]) for k, r in beam(10000).items()}
    res = []
    for g in MAIN_GROUPS:
        gk = sorted(k for k in SA if k[:2] == g)
        b = [B[k] for k in gk]
        s = [sum(SA[k]) / len(SA[k]) for k in gk]
        sbest = [min(SA[k]) for k in gk]
        spread = sum(max(SA[k]) - min(SA[k]) for k in gk) / len(gk)
        d = [x - y for x, y in zip(s, b)]
        p = wilcoxon(s, b).pvalue if any(abs(x) > 1e-9 for x in d) else 1.0
        res.append([g, sum(b) / 10, sum(s) / 10, sum(sbest) / 10, spread, p, sum(d)])
    adj = holm([r[5] for r in res])
    out = Report("sa_time_matched.txt")
    out("group    beam10k  SA(mean 5)  SA(best of 5)  seed range   p      p_Holm  recommendation")
    tb = ts = 0
    for i, (g, b, s, sb, sd, p, dd) in enumerate(res):
        rec = ("beam" if dd > 0 else "SA") if adj[i] < 0.05 else "no difference"
        tb += b
        ts += s
        out(f"{label(g):>6s} {b:7.1f} {s:10.2f} {sb:12.1f} {sd:12.2f}    {p:6.3f} {adj[i]:6.3f}  {rec}")
    out(f"SUM     {tb:7.1f} {ts:10.2f}")
    out.save()


if __name__ == "__main__":
    sa_60s()
    sa_time_matched()
