"""Section 6.4 (longer sequences): Table 7 and the numbers of the section. The groups with 10 colors and 4x4 and 8x8
buffers: N = 100 from the main set, N = 500 and 1000 from the scalability set (instances/scalability/)."""
import pandas as pd

from common import LCBS, benchmark, buffer_tex, load, pct, span

METHODS = ["RH-DP", "LCBS 1k", "LCBS 10k"]


def runs():
    """Runs of the three methods on the 60 instances (columns method, lanes, N, instance, cost, time)."""
    def frame(df, method):
        g = df["instance"].str.extract(r"instance_10_(\d)_(\d+)_\d+\.mix$").astype(int)
        return pd.DataFrame({"method": method, "lanes": g[0], "N": g[1], "instance": df["instance"],
                             "cost": df["cost"], "time": df["time"]})

    lcbs = load("scalability/lcbs.csv", **LCBS)
    rhdp = load("scalability/rhdp.csv")
    bench, _ = benchmark()
    short = bench[(bench["block"] == "Main") & bench["group"].isin(["10_4x4", "10_8x8"])]
    out = pd.concat([frame(rhdp, "RH-DP"), frame(lcbs[lcbs["beta"] == 1000], "LCBS 1k"),
                     frame(lcbs[lcbs["beta"] == 10000], "LCBS 10k")]
                    + [frame(short[short["method"] == m], m) for m in METHODS])
    assert out.groupby(["lanes", "N", "method"]).size().eq(10).all() and len(out) == 180
    return out


def run(tables, num):
    r = runs()
    cost = r.groupby(["lanes", "N", "method"])["cost"].mean().unstack()[METHODS]
    time = r.groupby(["lanes", "N", "method"])["time"].mean().unstack()[METHODS]
    lower10 = -pct(cost["LCBS 10k"], cost["RH-DP"])
    rows = []
    for lanes in (4, 8):
        for n in (100, 500, 1000):
            c = cost.loc[(lanes, n)]
            best = round(c.min(), 1)
            cells = [f"\\textbf{{{v:.1f}}}" if round(v, 1) == best else f"{v:.1f}" for v in c]
            rows.append(" & ".join([buffer_tex(lanes), str(n)] + cells + [f"${-lower10[(lanes, n)]:.1f}$"]
                                   + [f"{v:.1f}" for v in time.loc[(lanes, n)]]) + " \\\\\n")
        rows.append("\\midrule\n")
    tables["scalability_rows.tex"] = "".join(rows[:-1])

    n_ = cost.index.get_level_values("N")
    per_car = cost.div(n_, axis=0)
    time_per_car = time.div(n_, axis=0)
    num.section("6.4 Longer sequences (10 colors)")
    num.add("LCBS 10k below RH-DP (%), (lanes, N)", ", ".join(f"{k}: {v:.0f}" for k, v in lower10.items()))
    num.add("LCBS 1k below RH-DP (%), (lanes, N)",
            ", ".join(f"{k}: {v:.0f}" for k, v in (-pct(cost["LCBS 1k"], cost["RH-DP"])).items()))
    new = r[r["N"] > 100].pivot_table(index="instance", columns="method", values="cost")
    num.add("new instances where LCBS 10k is better than RH-DP",
            f"{int((new['LCBS 10k'] < new['RH-DP']).sum())} of {len(new)}")
    num.add("color changes per car, (lanes, N)", "\n" + per_car.round(3).to_string())
    for lanes in (4, 8):
        ratio = time_per_car.loc[(lanes, 1000)] / time_per_car.loc[(lanes, 100)]
        num.add(f"{lanes}x{lanes}, time per car with N = 1000 vs N = 100 (%), each method",
                ", ".join(f"{m} {pct(v, 1):.1f}" for m, v in ratio.items()))
    num.add("time of LCBS 1k / time of RH-DP, (lanes, N)",
            span(time["LCBS 1k"] / time["RH-DP"], digits=2))
