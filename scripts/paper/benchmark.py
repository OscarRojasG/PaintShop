"""Section 6.2 (comparison with the literature): Tables 5 and 6, Tables S3 and S4 of the Supplementary Material, and
the numbers of the section, of the abstract, the introduction and the conclusions."""
import pandas as pd
from scipy.stats import binomtest

from common import (BLOCKS, GROUP, METHODS, PUBLISHED_TIME, SET_NAMES, SQUARE_BLOCKS, benchmark, block_means,
                    buffer_tex, group_order, holm, instance_fields, lcbs_runs, optima, pct, published_lutz2025,
                    scoreboard, span, tex_row, vbs_10h, with_groups)

OPT_SIZES = ["2x2", "3x3"]
OPT_SHORT = {"Main": "Main", "Initially filled": "Initially filled", "Imbalanced, exponential": "Imbalanced, exp.",
             "Imbalanced, linear": "Imbalanced, lin."}


def results_tables(tables, means, runs):
    """Table 5 (means per set) and Table S3 (means per group)."""
    by_block, _, total = block_means(means)
    times = runs.groupby(["method", "block"])["time"].mean().unstack("method")
    total_time = runs.groupby("method")["time"].mean()
    published_times = [PUBLISHED_TIME, PUBLISHED_TIME]
    ours = METHODS[2:]

    rows = [tex_row([b, str(len(means.loc[b]))], by_block.loc[b].tolist()) for b in BLOCKS]
    rows += ["\\midrule\n", tex_row(["All sets", str(len(means))], total.tolist()),
             tex_row(["Time (s) &"], published_times + total_time[ours].tolist(), bold=False)]
    tables["main_results_sets_rows.tex"] = "".join(rows)

    rows = []
    for b in BLOCKS:
        g = means.loc[b]
        rows.append(f"\\multicolumn{{7}}{{l}}{{\\emph{{{b}}}}} \\\\\n")
        for grp in group_order(g.index):
            colors, size = grp.split("_")
            rows.append(tex_row([colors, buffer_tex(size)], g.loc[grp].tolist()))
        rows.append("\\cmidrule{1-7}\n")
        rows.append(tex_row(["\\multicolumn{2}{l}{Mean}"], by_block.loc[b].tolist()))
        rows.append(tex_row(["\\multicolumn{2}{l}{Time (s)}"], published_times + times.loc[b, ours].tolist(),
                            bold=False))
        rows.append("\\midrule\n")
    rows.append(tex_row(["\\multicolumn{2}{l}{All sets}"], total.tolist()))
    rows.append(tex_row(["\\multicolumn{2}{l}{Time (s)}"], published_times + total_time[ours].tolist(), bold=False))
    tables["main_results_rows.tex"] = "".join(rows)


def optimality(means):
    """Mean optimum, gap of every method (%) and instances where LCBS 10k is optimal, per group with a known optimum
    (index block, group), and the per-instance comparison of RH-DP and LCBS with the optimum."""
    opt = pd.Series(optima(), name="opt").rename_axis("instance").reset_index()
    opt = with_groups(pd.concat([opt, pd.DataFrame([instance_fields(p) for p in opt["instance"]])], axis=1))
    assert len(opt) == 240 and opt.groupby(["block", "group"]).size().eq(10).all()
    z = opt.groupby(["block", "group"])["opt"].mean()
    gaps = pct(means.loc[z.index], z.to_numpy()[:, None])
    runs, _ = benchmark()
    hit = runs.merge(opt[["instance", "opt"]], on="instance").assign(hit=lambda d: d["cost"] == d["opt"])
    hits = hit.groupby(["method", "block", "group"])["hit"].sum().unstack("method")
    return z, gaps, hits


def optimality_tables(tables, z, gaps, hits):
    """Table 6 (per set and buffer size) and Table S4 (per group)."""
    def cells(z_mean, g, n_hit, n):
        best = min(round(v, 1) for v in g)
        vals = [f"\\textbf{{{v:.1f}}}" if round(v, 1) == best else f"{v:.1f}" for v in g]
        return [f"{z_mean:.1f}"] + vals + [f"{int(n_hit)}/{n}"]

    rows = []
    for b in SQUARE_BLOCKS:
        rows.append(f"\\multicolumn{{9}}{{l}}{{\\emph{{{b}}}}} \\\\\n")
        for grp in group_order(z.loc[b].index):
            colors, size = grp.split("_")
            k = (b, grp)
            rows.append(" & ".join([colors, buffer_tex(size)] + cells(z[k], gaps.loc[k], hits.loc[k, "LCBS 10k"], 10))
                        + " \\\\\n")
        rows.append("\\midrule\n")
    tables["optimality_rows.tex"] = "".join(rows[:-1])

    size = pd.Series([g.split("_")[1] for _, g in z.index], index=z.index)
    rows = []
    for s in OPT_SIZES:
        parts = [(OPT_SHORT[b], [(b, g) for b2, g in z.index if b2 == b and size[(b, g)] == s]) for b in SQUARE_BLOCKS]
        parts.append(("All", [k for k in z.index if size[k] == s]))
        for i, (label, keys) in enumerate(parts):
            if label == "All":
                rows.append("\\cmidrule(l){2-9}\n")
            first = f"\\multirow{{5}}{{*}}{{{buffer_tex(s)}}}" if i == 0 else ""
            rows.append(" & ".join([first, label] + cells(z[keys].mean(), gaps.loc[keys].mean(),
                                                         hits.loc[keys, "LCBS 10k"].sum(), 10 * len(keys)))
                        + " \\\\\n")
        rows.append("\\midrule\n")
    tables["optimality_sets_rows.tex"] = "".join(rows[:-1])


def statistical_tests(num, runs, means):
    """Paired Wilcoxon tests per set (imbalanced set split by color distribution, Holm correction), sign test over
    the groups against VBS, and per-instance comparison with the results published by Stappert et al. (C&IE)."""
    pi = runs.pivot_table(index=GROUP + ["index", "block"], columns="method", values="cost").reset_index()
    sc, _ = scoreboard(pi["LCBS 10k"], pi["RH-DP"])
    num.add("LCBS 10k vs RH-DP, instances better/equal/worse", sc)
    res = [scoreboard(d["LCBS 10k"], d["RH-DP"])[1] for _, d in pi.groupby("block")]
    num.add("LCBS 10k vs RH-DP, Wilcoxon per block (5 tests), largest Holm-adjusted p", f"{max(holm(res)):.1e}")
    better = means["LCBS 10k"] < means["VBS"]
    num.add("LCBS 10k vs VBS, groups with a lower mean", f"{int(better.sum())} of {len(better)}")
    num.add("  sign test, p (two-sided)", f"{binomtest(int(better.sum()), len(better)).pvalue:.1e}")
    main = pi[pi["set"] == "quadratic_buffer"].assign(size=lambda d: d["size"].astype(int))
    pub = main.set_index(["colors", "size", "index"]).join(published_lutz2025(), how="inner")
    assert len(pub) == 170
    for col in ["RL (all masks)", "Greedy", "Gurobi"]:
        sc, p = scoreboard(pub["LCBS 10k"], pub[col])
        num.add(f"LCBS 10k vs published {col} (main set), better/equal/worse; Wilcoxon p", f"{sc}; {p:.1e}")


def numbers_benchmark(num, means, runs):
    _, by_set, total = block_means(means)
    by_block = means.groupby(level="block", sort=False).mean().reindex(BLOCKS)
    t = runs.groupby("method")["time"].mean()
    ours = ["RH-DP", "LCBS 1k", "LCBS 10k"]
    others = means[["RL", "VBS", "RH-DP"]].min(axis=1)

    num.section("6.2.1 Benchmark results")
    num.add("groups where LCBS 10k has the lowest mean", f"{int((means['LCBS 10k'] < others).sum())} of {len(means)}")
    num.add("mean time per instance (s), " + ", ".join(ours), ", ".join(f"{t[m]:.1f}" for m in ours))
    for m in ["VBS", "RL", "RH-DP"]:
        num.add(f"LCBS 10k vs {m}, whole benchmark (%)", f"{pct(total['LCBS 10k'], total[m]):.1f}")
    num.add("LCBS 10k vs VBS per block (%)",
            ", ".join(f"{b} {pct(by_block.loc[b, 'LCBS 10k'], by_block.loc[b, 'VBS']):.1f}" for b in BLOCKS))
    main_10h = vbs_10h().mean()
    num.add("VBS (10 h), main set, mean per instance", f"{main_10h:.1f}")
    num.add("LCBS 10k vs VBS (10 h), main set (%)", f"{pct(by_block.loc['Main', 'LCBS 10k'], main_10h):.1f}")
    statistical_tests(num, runs, means)

    num.add("LCBS 1k vs LCBS 10k, whole benchmark (%)", f"{pct(total['LCBS 1k'], total['LCBS 10k']):.1f}")
    num.add("groups where LCBS 1k is better than RL, VBS and RH-DP",
            f"{int((means['LCBS 1k'] < others).sum())} of {len(means)}")
    num.add("LCBS 1k vs VBS, whole benchmark (%)", f"{pct(total['LCBS 1k'], total['VBS']):.1f}")

    narrow = lcbs_runs("beam/beam_small_widths.csv", beta=10)
    assert len(narrow) == 790
    nm = narrow.groupby(["block", "group"])["cost"].mean()
    n_set = nm.groupby(lambda k: k[0].split(",")[0]).mean().reindex(SET_NAMES)
    num.add("LCBS width 10, mean time per instance (s)", f"{narrow['time'].mean():.3f}")
    num.add("LCBS width 10, sets where it is better than both VBS and RH-DP",
            f"{int(((n_set < by_set['VBS']) & (n_set < by_set['RH-DP'])).sum())} of 4")
    num.add("LCBS width 10, whole benchmark (mean per instance); VBS; RH-DP",
            f"{nm.mean():.1f}; {total['VBS']:.1f}; {total['RH-DP']:.1f}")
    num.add("LCBS width 10, main set; VBS (10 h)", f"{nm.loc['Main'].mean():.1f}; {main_10h:.1f}")

    num.add("RH-DP vs VBS, whole benchmark (%)", f"{pct(total['RH-DP'], total['VBS']):.1f}")
    worse = means.index[means["RH-DP"] >= means["VBS"]]
    num.add("groups where RH-DP is better than VBS", f"{len(means) - len(worse)} of {len(means)}")
    num.add("  groups where it is not", ", ".join(f"{b} {g}" for b, g in worse))
    num.add("groups where LCBS 1k is better than RH-DP",
            f"{int((means['LCBS 1k'] < means['RH-DP']).sum())} of {len(means)}")
    num.add("time of RH-DP / time of LCBS 1k", f"{t['RH-DP'] / t['LCBS 1k']:.1f}")


def numbers_optimality(num, z, gaps, hits):
    num.section("6.2.2 Optimality gap (gap of a group: on its means, %)")
    size = pd.Series([g.split("_")[1] for _, g in z.index], index=z.index)
    colors = pd.Series([int(g.split("_")[0]) for _, g in z.index], index=z.index)
    for s in OPT_SIZES:
        k = size == s
        n = 10 * int(k.sum())
        for m in ["LCBS 1k", "LCBS 10k", "RH-DP"]:
            num.add(f"{s}: {m}, instances at the optimum", f"{int(hits.loc[k, m].sum())} of {n}")
        for m in METHODS:
            num.add(f"{s}: {m}, gap per group (range; mean)", f"{span(gaps.loc[k, m])}; {gaps.loc[k, m].mean():.1f}")
        five = k & (colors == 5)
        num.add(f"{s}: LCBS 10k, instances at the optimum in the groups with 5 colors",
                f"{int(hits.loc[five, 'LCBS 10k'].sum())} of {10 * int(five.sum())}")
        main = [g for (b, g) in z.index[k] if b == "Main"]
        h = pct(vbs_10h().loc[main], z.loc["Main"].loc[main])
        num.add(f"{s}: VBS (10 h), main set, gap per group (range)", span(h))

    num.section("Abstract, introduction and conclusions (2x2 and 3x3 groups)")
    g = gaps["LCBS 10k"]
    num.add("LCBS 10k, mean gap; largest gap of a group", f"{g.mean():.1f}; {g.max():.1f}")
    num.add("VBS, mean gap", f"{gaps['VBS'].mean():.1f}")


def run(tables, num):
    runs, means = benchmark()
    results_tables(tables, means, runs)
    z, gaps, hits = optimality(means)
    optimality_tables(tables, z, gaps, hits)
    numbers_benchmark(num, means, runs)
    numbers_optimality(num, z, gaps, hits)
