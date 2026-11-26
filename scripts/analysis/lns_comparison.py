"""Large neighborhood search (beam search start + beam search repair) on the main set:
  lns_tuning.txt  window length x repair width, 30 s, 6 tuning instances (sum of costs)
  lns_60s.txt     LNS 60 s (seed 1) against beam 10k and SA 60 s (seed 1): group means, wins/ties/losses and
                  Wilcoxon signed-rank test per group with Holm correction over the 17 groups; gap to the proven
                  optima on 2x2 and 3x3.
"""
import os
from collections import defaultdict

from scipy.stats import wilcoxon

from common import EXPERIMENTS, MAIN_GROUPS, Report, label, load


def key(r):
    return (r["colors"], int(r["size"]), r["index"])


def costs(rel, **flt):
    return {key(r): int(r["cost"]) for r in load(rel, **flt)}


def holm(p):
    order = sorted(range(len(p)), key=lambda i: p[i])
    adj, run = [0.0] * len(p), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = run
    return adj


def test(a, b):
    d = [x - y for x, y in zip(a, b)]
    nz = [x for x in d if x != 0]
    if not nz:
        return 1.0
    method = "exact" if len(set(map(abs, nz))) == len(nz) else "approx"
    return wilcoxon(a, b, zero_method="wilcox", method=method).pvalue


def tuning():
    out = Report("lns_tuning.txt")
    out("Sum of costs on the 6 tuning instances (30 s, seed 1), by window length (decisions) and repair width.")
    for rnd, rel in [(1, "lns/lns_tuning.txt"), (2, "lns/lns_tuning_round2.txt")]:
        recs = load(rel)
        tot = defaultdict(int)
        for r in recs:
            tot[(r["window"], int(r["repair_width"]))] += int(r["cost"])
        ins = {r["instance"] for r in recs}
        ref = {name: sum(int(r["cost"]) for r in load(f, **flt) if r["instance"] in ins)
               for name, f, flt in [("beam 10k", "beam_fragtr/beam_fragtr_quadratic.txt", {"beta": 10000}),
                                    ("SA 60 s", "sa/sa_60s.txt", {})]}
        out(f"round {rnd} (reference: " + ", ".join(f"{k} {v}" for k, v in ref.items()) + ")")
        for c in sorted(tot, key=lambda c: (tot[c], c)):
            out(f"  window {c[0]:>6s}  width {c[1]:5d}  sum {tot[c]:4d}")
    out.save()


def optima():
    opt = costs("exact/exact_2x2.txt")
    for r in load("exact/exact_3x3_attempt.txt"):
        if r.get("status", "solved") != "unsolved" and r["dataset"] == "quadratic_buffer":
            opt[key(r)] = int(r["cost"])
    for r in load("exact/astar_3x3_quadratic.txt"):
        opt[key(r)] = int(r["cost"])
    return opt


def main_table():
    lns = costs("lns/lns_60s.txt")
    b10 = costs("beam_fragtr/beam_fragtr_quadratic.txt", beta=10000)
    sa = costs("sa/sa_60s.txt")
    opt = optima()
    out = Report("lns_60s.txt")
    out("group    beam10k  SA60  LNS60 | LNS vs beam10k: w/t/l  p_Holm | LNS vs SA60: w/t/l  p_Holm | optimum  LNS gap")
    rows, pb, ps = [], [], []
    for g in MAIN_GROUPS:
        gk = sorted(k for k in lns if k[:2] == g)
        if not gk:
            continue
        l, b, s = ([d[k] for k in gk] for d in (lns, b10, sa))
        pb.append(test(l, b))
        ps.append(test(l, s))
        rows.append((g, gk, l, b, s))
    hb, hs = holm(pb), holm(ps)
    tot = [0, 0, 0]
    for (g, gk, l, b, s), p1, p2 in zip(rows, hb, hs):
        n = len(gk)
        wl = lambda a, c: f"{sum(x < y for x, y in zip(a, c))}/{sum(x == y for x, y in zip(a, c))}/{sum(x > y for x, y in zip(a, c))}"
        ok = [k for k in gk if k in opt]
        o = ""
        if len(ok) == n:
            om = sum(opt[k] for k in gk) / n
            o = f"{om:6.1f}  {100 * (sum(l) / n - om) / om:5.1f}%"
        out(f"{label(g):>6s}  {sum(b) / n:7.1f} {sum(s) / n:5.1f} {sum(l) / n:6.1f} |    {wl(l, b):>8s}   {p1:6.3f} |"
            f"   {wl(l, s):>8s}  {p2:6.3f} | {o}")
        tot = [tot[0] + sum(b) / n, tot[1] + sum(s) / n, tot[2] + sum(l) / n]
    out(f"SUM     {tot[0]:7.1f} {tot[1]:5.1f} {tot[2]:6.1f}")
    allk = sorted(lns)
    for name, ref in [("beam 10k", b10), ("SA 60 s", sa)]:
        l, r = [lns[k] for k in allk], [ref[k] for k in allk]
        w = sum(x < y for x, y in zip(l, r)), sum(x == y for x, y in zip(l, r)), sum(x > y for x, y in zip(l, r))
        out(f"All {len(allk)} instances, LNS vs {name}: w/t/l {w[0]}/{w[1]}/{w[2]}, Wilcoxon p = {test(l, r):.1e}")
    mn = sum(min(b10[k], sa[k]) for k in allk) / 10
    out(f"Sum of group means of the per-instance minimum of beam 10k and SA 60 s: {mn:.1f}")
    out("Per-group p-values: Wilcoxon signed-rank (n = 10), Holm correction over the 17 groups.")
    out.save()


if __name__ == "__main__":
    if os.path.exists(os.path.join(EXPERIMENTS, "lns/lns_tuning.txt")):
        tuning()
    if os.path.exists(os.path.join(EXPERIMENTS, "lns/lns_60s.txt")):
        main_table()
