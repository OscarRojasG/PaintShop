"""Section S1 of the Supplementary Material (continuity of the flow): Table S1 and the numbers of the section."""
from common import BLOCKS, benchmark, lcbs_runs, pct, span

CAPS = [0, 20, 10, 5]  # 0: no cap


def run(tables, num):
    runs = lcbs_runs("flow/beam_run_cap.csv")
    assert ((runs["run_cap"] == 0) | (runs["max_run"] <= runs["run_cap"])).all()
    _, means = benchmark()
    gm = runs.groupby(["beta", "run_cap", "block", "group"])["cost"].mean()
    for b, m in [(1000, "LCBS 1k"), (10000, "LCBS 10k")]:  # without a cap, the runs of the main experiment
        assert (gm.loc[(b, 0)] - means[m]).abs().max() < 1e-9
    vbs = means["VBS"]
    nocap = runs[(runs["run_cap"] == 0) & (runs["beta"] == 10000)]
    longest = nocap.groupby("block")["max_run"]

    def mean_by_block(b):
        """Mean per instance of each block and cap, and of the whole benchmark ('All sets')."""
        g = gm.loc[b].unstack("run_cap")[CAPS]
        out = g.groupby(level="block").mean().reindex(BLOCKS)
        out.loc["All sets"] = g.mean()
        return out

    by_block = mean_by_block(10000)
    vbs_block = vbs.groupby(level="block").mean()
    vbs_block["All sets"] = vbs.mean()
    rows = []
    for name in BLOCKS:
        rows.append(f"{name} & {vbs_block[name]:.1f} & " + " & ".join(f"{v:.1f}" for v in by_block.loc[name])
                    + f" & {longest.mean()[name]:.1f} & {longest.max()[name]:d} \\\\\n")
    rows.append("\\midrule\n")
    rows.append(f"All sets & {vbs.mean():.1f} & " + " & ".join(f"{v:.1f}" for v in by_block.loc["All sets"])
                + f" & {nocap['max_run'].mean():.1f} & {nocap['max_run'].max():d} \\\\\n")
    tables["flow_rows.tex"] = "".join(rows)

    num.section("Supplementary Material S1 (continuity of the flow)")
    num.add("width 10000 without a cap, longest exclusive run: mean; maximum",
            f"{nocap['max_run'].mean():.1f}; {nocap['max_run'].max()}")
    rhdp_total = means["RH-DP"].mean()
    for b in (10000, 1000):
        t = mean_by_block(b)
        rise = pct(t[CAPS[1:]], t[[0]].to_numpy())
        num.add(f"width {b}, cost rise with each cap, whole benchmark (%)",
                ", ".join(f"K = {k} {rise.loc['All sets', k]:.1f}" for k in CAPS[1:]))
        num.add(f"width {b}, cost rise per block, K = 20 and 10 (%)", span(rise.loc[BLOCKS, [20, 10]].values.ravel()))
        num.add(f"width {b}, cost rise per block, K = 5 (%)",
                ", ".join(f"{k} {rise.loc[k, 5]:.1f}" for k in BLOCKS))
        below = -pct(t[5], vbs_block.reindex(t.index))
        num.add(f"width {b}, K = 5 below VBS (%): whole benchmark; per block",
                f"{below['All sets']:.1f}; {span(below[BLOCKS])}")
        num.add(f"width {b}, K = 5 below RH-DP, whole benchmark (%)", f"{-pct(t.loc['All sets', 5], rhdp_total):.1f}")
        worse = gm.loc[(b, 5)][gm.loc[(b, 5)] > vbs.reindex(gm.loc[(b, 5)].index)]
        num.add(f"width {b}, groups where K = 5 is worse than VBS",
                ", ".join(f"{k[0]} {k[1]}" for k in worse.index) or "none")
