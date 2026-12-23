"""Section 6.1 (calibration on the validation set): Tables 3 and 4, Table S2 of the Supplementary Material (tie-break
rules) and the numbers of both."""
from common import GROUP, LCBS, N_GROUPS, SET_NAMES, holm, load, pct, scoreboard, seed_mean, set_totals, span

SELECTED = (LCBS["guide"], LCBS["tr_weight"], LCBS["tie_break"])
BOUNDS = [("none", "None"), ("lb", "Colors"), ("frag", "Frag.")]
RULES = [("progress", "Progress"), ("cost-high", "Cost-high"), ("generation", "Generation"), ("key", "Key"),
         ("random", "Random")]
SETS_TOTAL = SET_NAMES + ["Total"]


def signed(x, digits=1, bold=False):
    s = "0.0" if abs(x) < 0.05 and digits == 1 else f"{x:+.{digits}f}"
    return f"$\\mathbf{{{s}}}$" if bold else f"${s}$"


def preliminary_scan(num):
    """Preliminary scan of w on the main validation set: the weights below 0.01 give identical results."""
    runs = load("beam_tuning/validation_prelim.csv")
    runs["tr_weight"] = runs["tr_weight"].astype(float)
    small = set_totals(runs, ["guide", "tr_weight"]).loc["Total"].unstack("guide").loc[[1e-4, 1e-3, 1e-2]]
    num.section("6.1 Calibration: preliminary scan (main validation set, width 1000)")
    num.add("w = 1e-4, 1e-3 and 1e-2 give identical totals for every bound", str((small.nunique() == 1).all()))


def lcbs_grid(tables, num):
    """Grid of LCBS (bound x weight x tie-break, width 1000): Table 3 and Table S2."""
    runs = load("beam_tuning/validation_b1000.csv")
    assert "symmetry" not in runs or (runs["symmetry"] == "full").all()  # column of files before experiments-v11
    assert (runs["beta"] == 1000).all()
    runs["tr_weight"] = runs["tr_weight"].astype(float)
    totals = set_totals(runs, ["guide", "tr_weight", "rule"])  # random: averaged over its seeds first
    assert totals.loc["Total"].idxmin() == SELECTED
    rel = pct(totals, totals[SELECTED].to_numpy()[:, None])  # per set, relative to the selected configuration
    weights = sorted(runs["tr_weight"].unique())

    tables["calibration_guide_rows.tex"] = "".join(
        f"{w:g} & " + " & ".join(signed(rel.loc["Total", (g, w, "fill")], bold=(g, w, "fill") == SELECTED)
                                 for g, _ in BOUNDS) + " \\\\\n" for w in weights)
    rows = []
    for s in SETS_TOTAL:
        if s == "Total":
            rows.append("\\midrule\n")
        rows.append(f"{s} & " + " & ".join(signed(rel.loc[s, ("frag", 0.4, r)], digits=2) for r, _ in RULES)
                    + " \\\\\n")
    tables["calibration_tiebreak_rows.tex"] = "".join(rows)

    num.section("6.1 Calibration (validation set, LCBS with width 1000; relative to the selected configuration, %)")
    num.add("weights w", ", ".join(f"{w:g}" for w in weights))
    total = rel.loc["Total"]
    num.add("w = 0, the three bounds", span([total[(g, 0.0, "fill")] for g, _ in BOUNDS]))
    num.add("w = 0.001, the three bounds", span([total[(g, 0.001, "fill")] for g, _ in BOUNDS]))
    best_w = {g: min(weights, key=lambda w: total[(g, w, "fill")]) for g, _ in BOUNDS}
    best_w.update({s: min(weights, key=lambda w: rel.loc[s, ("frag", w, "fill")]) for s in SET_NAMES})
    num.add("best weight of each bound and of each set (fragmentation bound)",
            ", ".join(f"{k} {v:g}" for k, v in best_w.items()))
    num.add("w = 0.4, no bound; remaining colors",
            f"{total[('none', 0.4, 'fill')]:.1f}; {total[('lb', 0.4, 'fill')]:.1f}")

    num.section("Supplementary Material S2 (tie-break rules, fragmentation bound, w = 0.4; relative to fill, %)")
    det = [r for r, _ in RULES if r != "random"]
    num.add("deterministic rules, whole validation set", span([total[("frag", 0.4, r)] for r in det]))
    num.add("deterministic rules, worse than fill on every set",
            str(all(rel.loc[s, ("frag", 0.4, r)] > 0 for s in SET_NAMES for r in det)))
    num.add("random rule, whole validation set; main set",
            f"{total[('frag', 0.4, 'random')]:.2f}; {rel.loc['Main', ('frag', 0.4, 'random')]:.2f}")
    sel = runs[(runs["guide"] == "frag") & (runs["tr_weight"] == 0.4)]
    seeds = sel[sel["rule"] == "random"]
    per_seed = [set_totals(seeds[seeds["seed"] == s], ["rule"]).loc["Total", "random"]
                for s in sorted(seeds["seed"].unique())]
    num.add("random rule, each seed, whole validation set",
            ", ".join(f"{pct(t, totals.loc['Total', SELECTED]):.2f}" for t in per_seed))
    pi = seed_mean(sel, ["rule"]).pivot_table(index=GROUP + ["index"], columns="rule", values="cost")
    tests = [scoreboard(pi["fill"], pi[r]) for r, _ in RULES]
    for (r, _), (sc, _), p in zip(RULES, tests, holm([p for _, p in tests])):
        b, e, w = (int(x) for x in sc.split("/"))
        n = b + e + w
        num.add(f"fill vs {r}: instances better / worse (%); Holm-adjusted p",
                f"{100 * b / n:.0f} / {100 * w / n:.0f}; {p:.1e}")


def rhdp_grid(tables, num):
    """Grid of RH-DP (end-state rule x window, M = 50 000): Table 4."""
    runs = load("epping/validation_epping_all_sets.csv")
    assert "symmetry" not in runs or (runs["symmetry"] == "full").all()  # column of files before experiments-v11
    assert (runs["max_states"] == 50000).all()
    totals = set_totals(runs, ["select", "window"])
    truncated = runs.assign(t=runs["truncated"] > 0).groupby(["select", "window"])["t"].mean() * 100
    order = totals.loc["Total"].sort_values().index
    best = order[0]
    rows = []
    for c in order:
        means = [totals.loc[s, c] / N_GROUPS[s] for s in SETS_TOTAL]
        all_sets = f"\\textbf{{{means[-1]:.1f}}}" if c == best else f"{means[-1]:.1f}"
        rows.append(f"{'Cost + bound' if c[0] == 'bound' else 'Cost'} & {c[1]} & "
                    + " & ".join(f"{m:.1f}" for m in means[:-1])
                    + f" & {all_sets} & {pct(totals.loc['Total', c], totals.loc['Total', best]):.1f}"
                    + f" & {truncated[c]:.1f} \\\\\n")
    tables["calibration_epping_rows.tex"] = "".join(rows)

    num.section("6.1 Calibration of RH-DP (validation set, M = 50 000)")
    num.add("selected (end state, window); next configuration and its difference (%)",
            f"{best[0]}, {best[1]}; {order[1][0]}, {order[1][1]}: "
            f"{pct(totals.loc['Total', order[1]], totals.loc['Total', best]):.1f}")
    num.add("windows that improve with the bound",
            ", ".join(f"{w}: {totals.loc['Total', ('bound', w)] < totals.loc['Total', ('cost', w)]}"
                      for w in sorted(runs["window"].unique())))
    num.add("runs that truncate at least one stage (%)", span(truncated))


def run(tables, num):
    preliminary_scan(num)
    lcbs_grid(tables, num)
    rhdp_grid(tables, num)
