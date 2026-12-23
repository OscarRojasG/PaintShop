"""Section 6.3 (quality and running time): data of Figure 2 and the numbers of the section."""
import pandas as pd

from common import N_GROUPS, SET_NAMES, SETS, benchmark, block_means, load, pct, set_totals, span, vbs_10h

SLUG = {"Main": "main", "Initially filled": "filled", "Imbalanced": "imbalanced", "Rectangular": "rectangular"}
SQUARE = ["Main", "Initially filled", "Imbalanced"]


def curve(df, param):
    """Mean cost and mean time per instance of each set (rows) for each value of the parameter (columns)."""
    cost = set_totals(df, [param]).loc[SET_NAMES].div(pd.Series(N_GROUPS)[SET_NAMES], axis=0)
    time = df.groupby(["set", param])["time"].mean().unstack().rename(index=SETS).loc[SET_NAMES]
    return cost, time


def run(figures, num):
    lcbs = load("beam/quality_time_all_sets.csv", tr_weight=0.4)
    rhdp = load("epping/quality_time_all_sets.csv")
    curves = {"bs": curve(lcbs, "beta"), "ep": curve(rhdp, "max_states")}
    for name, (cost, time) in curves.items():
        for s in SET_NAMES:
            figures[f"qt_{name}_{SLUG[s]}.dat"] = pd.DataFrame(
                {"param": cost.columns, "time": time.loc[s].values, "cost": cost.loc[s].values}).to_csv(
                sep=" ", index=False, float_format="%.4f")

    (bc, bt), (ec, et) = curves["bs"], curves["ep"]
    widths, budgets = list(bc.columns), list(ec.columns)
    pairs = list(zip(widths, budgets))  # each budget M was chosen to match the time of one width
    _, means = benchmark()
    vbs = block_means(means)[1]["VBS"]

    num.section("6.3 Quality and running time (20 runs in parallel per machine)")
    num.add("widths; budgets M", f"{', '.join(map(str, widths))}; {', '.join(map(str, budgets))}")
    num.add("time of RH-DP vs time of the matching width, every set and pair (%)",
            span([pct(et.loc[s, m], bt.loc[s, b]) for s in SET_NAMES for b, m in pairs]))
    lower = pd.DataFrame({b: -pct(bc[b], ec[m]) for b, m in pairs})  # LCBS below RH-DP (%)
    num.add("LCBS below RH-DP at matching times, square-buffer sets (%)", span(lower.loc[SQUARE].values.ravel()))
    num.add("LCBS below RH-DP at matching times, rectangular set (%)", span(lower.loc["Rectangular"]))
    (b1, m1), (b2, m2) = pairs[-2], pairs[-1]
    num.add(f"RH-DP from M = {m1} to {m2}, time ratio; cost decrease (%)",
            f"{(et[m2] / et[m1]).mean():.1f}; " + span(-pct(ec[m2], ec[m1])))
    num.add(f"LCBS from width {b1} to {b2}, cost decrease (%)", span(-pct(bc[b2], bc[b1])))
    num.add(f"LCBS {b2} below RH-DP {m2}, square-buffer sets; rectangular set (%)",
            f"{span(lower.loc[SQUARE, b2])}; {lower.loc['Rectangular', b2]:.1f}")
    b0 = widths[0]
    num.add(f"width {b0}, mean time (s) per set", span(bt[b0], digits=2))
    num.add(f"width {b0} better than RH-DP with M = {m2} on every set", str((bc[b0] < ec[m2]).all()))
    num.add(f"time of RH-DP with M = {m2} / time of width {b2}", span(et[m2] / bt[b2], digits=2))
    num.add(f"width {b0} better than VBS on every set", str((bc[b0] < vbs).all()))
    for s in SET_NAMES:
        below = [m for m in budgets if ec.loc[s, m] < vbs[s]]
        num.add(f"RH-DP below VBS, {s}: smallest M; its time (s)",
                f"{below[0]}; {et.loc[s, below[0]]:.2f}" if below else "never")
    main_10h = vbs_10h().mean()
    below = [m for m in budgets if ec.loc["Main", m] < main_10h]
    num.add("main set, VBS (10 h); smallest M of RH-DP below it; its cost",
            f"{main_10h:.1f}; {below[0]}; {ec.loc['Main', below[0]]:.1f}")
    num.add(f"main set, width {b0} below VBS (10 h)", str(bc.loc["Main", b0] < main_10h))
