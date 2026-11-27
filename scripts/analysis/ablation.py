"""Ablation of the beam search guide on the main set, and comparison with the rolling-horizon DP adapted from Epping
(2004).

Beam search variants (widths 1k and 10k, mean over the 5 seeds of the random tie-break): the selected configuration
(fragmentation bound, transition weight w = 0.4); each other bound of the guide with its best configuration on the
validation set (none and lb, both with w = 0.4); and the selected bound without the weighted transitions (w = 0, and
w = 0.001, which only breaks ties; the value of the pilot). Only the selected configuration and Epping's DP follow the
timing protocol, so only their times are reported.

Output: experiments/tables/ablation.txt
"""
from collections import defaultdict

from common import MAIN_GROUPS, Report, label, load

EPPING_SELECTED = ("bound", "6")  # selected on the validation set (selection.txt)


def main():
    R, T = defaultdict(dict), defaultdict(dict)  # config -> {(colors, size, index): mean cost / mean time}
    acc = defaultdict(lambda: defaultdict(list))

    def key(r):
        return r["colors"], int(r["size"]), r["index"]

    for r in load("epping/epping_quadratic.csv"):
        c = f"Ep_{r['select']}{r['window']}"
        R[c][key(r)], T[c][key(r)] = int(r["cost"]), float(r["time"])
    for rel in ("beam/beam_quadratic.csv", "ablation/beam_ablation_quadratic.csv"):
        for r in load(rel):
            c = f"{r['guide']}_w{r['tr_weight']}_{r['beta'][:-3]}k"
            acc[c][key(r)].append((int(r["cost"]), float(r["time"])))
    for c, d in acc.items():
        for k, v in d.items():
            R[c][k] = sum(x for x, _ in v) / len(v)
            T[c][k] = sum(t for _, t in v) / len(v)
    keys = list(R["frag_w0.4_1k"])
    ep = [c for c in R if c.startswith("Ep_")]
    for k in keys:
        R["Ep_best"][k] = min(R[c][k] for c in ep)
        T["Ep_best"][k] = sum(T[c][k] for c in ep)
    sel = "Ep_" + "".join(EPPING_SELECTED)

    cols = [sel, "Ep_best"] + [f"{v}_{b}k" for b in (1, 10) for v in
                               ("none_w0.4", "lb_w0.4", "frag_w0", "frag_w0.001", "frag_w0.4")]
    timed = {sel, "Ep_best", "frag_w0.4_1k", "frag_w0.4_10k"}
    out = Report("ablation.txt")
    out("Sum of the group means of the main set (beam search: mean over 5 seeds). Columns:")
    out(f"  {sel} = Epping's DP, selected configuration; Ep_best = best of its 6 configurations per instance (oracle;")
    out("  its time = sum of the 6); <bound>_w<weight>_<width>: beam search (frag_w0.4 = selected).")
    out()
    for part in (cols[:2] + cols[2:7], cols[7:]):
        out("group     " + "".join(f"{c:>16}" for c in part))
        tot = defaultdict(float)
        for g in MAIN_GROUPS:
            gk = [k for k in keys if k[:2] == g]
            vals = [sum(R[c][k] for k in gk) / len(gk) for c in part]
            for c, v in zip(part, vals):
                tot[c] += v
            out(f"{label(g):>8s}  " + "".join(f"{v:16.1f}" for v in vals))
        out("SUM       " + "".join(f"{tot[c]:16.1f}" for c in part))
        ref = {c: tot["frag_w0.4_" + c.rsplit("_", 1)[1]] for c in part if not c.startswith("Ep_")}
        out("vs select " + "".join(f"{100 * (tot[c] / ref[c] - 1):+15.1f}%" if c in ref else f"{'-':>16}"
                                   for c in part))
        out("mean t (s)" + "".join(f"{sum(T[c].values()) / len(T[c]):16.1f}" if c in timed else f"{'-':>16}"
                                   for c in part))
        out()
    for c in sorted(ep):
        s = sum(sum(R[c][k] for k in keys if k[:2] == g) / 10 for g in MAIN_GROUPS)
        out(f"{c}: sum {s:.1f}  mean t {sum(T[c].values()) / len(T[c]):.1f}s")
    out.save()


if __name__ == "__main__":
    main()
