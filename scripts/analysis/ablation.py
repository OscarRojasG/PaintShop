"""Ablation of the beam search guide (none / lbtr / fragtr) and comparison with the rolling-horizon DP adapted from
Epping (2004) on the main set.

Output: experiments/tables/ablation.txt
"""
from collections import Counter, defaultdict

from common import MAIN_GROUPS, Report, label, load


def main():
    R, T = defaultdict(dict), defaultdict(dict)

    def add(cfg, r):
        k = (r["colors"], int(r["size"]), r["index"])
        R[cfg][k], T[cfg][k] = int(r["cost"]), float(r["time"])

    for r in load("epping/epping_quadratic.txt"):
        add(("eppingf" if r["select"] == "bound" else "epping") + r["window"], r)
    for rel, guide in (("ablation/beam_none_quadratic.txt", "none"), ("beam_lbtr/beam_lbtr_quadratic.txt", "lbtr"),
                       ("beam_fragtr/beam_fragtr_quadratic.txt", "fragtr")):
        for r in load(rel, guide=guide):
            if r["beta"] in ("1000", "10000"):
                add(f"{guide}{r['beta'][:-3]}k", r)
    keys = list(R["fragtr1k"])
    ep = [c for c in R if c.startswith("epping")]
    for k in keys:
        R["Ep_best"][k] = min(R[c][k] for c in ep)
        T["Ep_best"][k] = sum(T[c][k] for c in ep)

    cols = ["Ep_best", "none1k", "none10k", "lbtr1k", "lbtr10k", "fragtr1k", "fragtr10k"]
    out = Report("ablation.txt")
    out("group     " + "".join(f"{c:>10}" for c in cols))
    tot = Counter()
    for g in MAIN_GROUPS:
        gk = [k for k in keys if k[:2] == g]
        vals = [sum(R[c][k] for k in gk) / len(gk) for c in cols]
        for c, v in zip(cols, vals):
            tot[c] += v
        out(f"{label(g):>8s}  " + "".join(f"{v:10.1f}" for v in vals))
    out("SUM       " + "".join(f"{tot[c]:10.1f}" for c in cols))
    out("mean t (s)" + "".join(f"{sum(T[c].values()) / len(T[c]):10.1f}" for c in cols))
    out("(Ep_best = best of the 6 configurations per instance; its time = sum of the 6)")
    for c in sorted(ep):
        s = sum(sum(R[c][k] for k in keys if k[:2] == g) / 10 for g in MAIN_GROUPS)
        out(f"{c}: sum {s:.1f}  mean t {sum(T[c].values()) / len(T[c]):.1f}s")
    out.save()


if __name__ == "__main__":
    main()
