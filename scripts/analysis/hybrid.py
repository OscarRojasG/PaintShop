"""Hybrid (discarded): SA for 55 s starting from the assignment of the beam search with width 1k.

Output: experiments/tables/hybrid.txt
"""
from collections import Counter

from common import MAIN_GROUPS, Report, label, load


def costs(rel, **flt):
    return {(r["colors"], int(r["size"]), r["index"]): int(r["cost"]) for r in load(rel, **flt)}


def main():
    cols = {"beam1k": costs("beam_fragtr/beam_fragtr_quadratic.csv", beta=1000),
            "beam10k": costs("beam_fragtr/beam_fragtr_quadratic.csv", beta=10000),
            "SA60": costs("sa/sa_60s.csv"), "hybrid60": costs("hybrid/hybrid_60s.csv")}
    out = Report("hybrid.txt")
    out("group     beam1k beam10k  SA60  hybrid60")
    tot = Counter()
    for g in MAIN_GROUPS:
        v = [sum(d[k] for k in d if k[:2] == g) / 10 for d in cols.values()]
        tot.update(dict(zip(cols, v)))
        out(f"{label(g):>6s}  " + " ".join(f"{x:7.1f}" for x in v))
    out("SUM      " + " ".join(f"{tot[c]:7.1f}" for c in cols))
    out.save()


if __name__ == "__main__":
    main()
