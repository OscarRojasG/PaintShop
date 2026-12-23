"""Section 6.5 (ablation study): Table 8 and the numbers of the section, including the sensitivity to the weight w
on the benchmark."""
from common import N_GROUPS, SET_NAMES, benchmark, block_means, load, pct, set_totals, span

SETS_TOTAL = SET_NAMES + ["Total"]
# (bound, w, name of the bound in the table, w in the table); the first is the selected configuration.
VARIANTS = [("frag", 0.4, "Fragmentation", "0.4"), ("none", 0.4, "None", "0.4"), ("frag", 0.0, "Fragmentation", "0"),
            ("none", 0.0, "None", "0")]
EXTRA = [("frag", 0.001), ("lb", 0.4)]  # quoted in the text only
SELECTED = VARIANTS[0][:2]


def signed(x):
    return "0.0" if abs(x) < 0.05 else f"{x:+.1f}"


def run(tables, num):
    runs = load("ablation/beam_ablation.csv", "beam/beam_quadratic.csv", "beam/beam_other_sets.csv",
                tie_break="fill")
    runs["tr_weight"] = runs["tr_weight"].astype(float)
    assert not runs.duplicated(["instance", "beta", "guide", "tr_weight"]).any()
    totals = {b: set_totals(runs[runs["beta"] == b], ["guide", "tr_weight"]).loc[SETS_TOTAL] for b in (1000, 10000)}
    rel = {b: pct(t, t[SELECTED].to_numpy()[:, None]) for b, t in totals.items()}

    rows = []
    for k, (g, w, gname, wname) in enumerate(VARIANTS):
        cells = [signed(v) for v in rel[10000][(g, w)]]
        cells = [f"\\textbf{{{c}}}" if k == 0 else (f"${c}$" if c[0] in "+-" else c) for c in cells]
        rows.append(f"{gname} & {wname} & " + " & ".join(cells) + " \\\\\n")
    tables["ablation_rows.tex"] = "".join(rows)

    num.section("6.5 Ablation study (benchmark; relative to the selected configuration, %)")
    for b in (1000, 10000):
        for g, w in [v[:2] for v in VARIANTS[1:]] + EXTRA:
            num.add(f"width {b}, bound {g}, w = {w:g}, per set and total",
                    ", ".join(f"{s} {v:+.1f}" for s, v in rel[b][(g, w)].items()))
    t = totals[10000][("frag", 0.0)]["Total"]
    num.add("width 10000 without the within-lane term vs width 1000 selected (%)",
            f"{pct(t, totals[1000][SELECTED]['Total']):.1f}")
    num.add("width 1000 selected vs width 10000 selected (%)",
            f"{pct(totals[1000][SELECTED]['Total'], totals[10000][SELECTED]['Total']):.1f}")
    for b in (1000, 10000):
        times = runs[runs["beta"] == b].groupby(["guide", "tr_weight"])["time"].mean()
        num.add(f"width {b}, mean time per instance of the variants (s)", span(times, digits=2))

    sens = load("beam/w_sensitivity_benchmark_beta1000.csv", tie_break="fill", guide="frag", beta=1000)
    sens["tr_weight"] = sens["tr_weight"].astype(float)
    st = set_totals(sens, ["tr_weight"]).loc[SETS_TOTAL]
    srel = pct(st, st[0.4].to_numpy()[:, None])
    num.section("6.5 Sensitivity to w (benchmark, width 1000; relative to w = 0.4, %)")
    num.add("weights", ", ".join(f"{w:g}" for w in st.columns))
    num.add("best weight of each set", ", ".join(f"{s} {st.loc[s].idxmin():g}" for s in SET_NAMES))
    num.add("neighboring weights (0.3, 0.5), total", span(srel.loc["Total", [0.3, 0.5]]))
    num.add("farther weights (0.2, 0.7), total", span(srel.loc["Total", [0.2, 0.7]]))
    _, means = benchmark()
    vbs_total = block_means(means)[2]["VBS"]
    num.add("w = 0.7 vs VBS, whole benchmark (%)", f"{pct(st.loc['Total', 0.7] / N_GROUPS['Total'], vbs_total):.1f}")
