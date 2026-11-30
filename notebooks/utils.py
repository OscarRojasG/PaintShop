"""Helpers of the analysis notebooks: reading the raw results (one CSV line per run, see `build/paintshop header
<solver>`) into DataFrames, aggregating them per group and per instance set, and formatting the tables.

Every reported total is a sum of group means (the metric of Stappert et al.): runs are first averaged over the seeds
of the random tie-break, then over the 10 instances of each group, and the group means are summed per set.
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import settings  # noqa: E402  (paths: settings.env / settings.local.env)

EXPERIMENTS = Path(settings.EXPERIMENTS_DIR)
FIGURES = EXPERIMENTS / "figures"

# Instance sets of the benchmark (folder -> label), in the order of the paper.
SETS = {
    "quadratic_buffer": "Main",
    "initially_filled_buffer": "Initially filled",
    "imbalanced_color_distributions": "Imbalanced",
    "rectangular_buffer": "Rectangular",
}
# The 17 groups of the main set (colors, lanes = lane capacity), in the order of the paper.
MAIN_GROUPS = [(5, 2), (5, 3), (5, 4)] + [(10, b) for b in range(2, 9)] + [(15, b) for b in range(2, 9)]

_NAME = re.compile(r"instance_(\d+)_([\dx]+)_(\d+)_(\d+)\.mix$")
GROUP = ["set", "subset", "colors", "size"]  # a group: 10 instances


def instance_fields(path):
    """Set, subset (color distribution of the imbalanced set, else empty), colors, size (lanes, or lanes x capacity)
    and index of an instance path."""
    m = _NAME.search(path)
    parts = path.split("/")
    return {"set": parts[2], "subset": parts[3] if parts[2] == "imbalanced_color_distributions" else "",
            "colors": int(m[1]), "size": m[2], "index": int(m[4])}


def load(*relpaths, **filters):
    """Rows of the given CSV files (relative to experiments/) whose columns equal the given filters, with the fields
    of the instance added and `seed` (the seed of the random tie-break, 0 for a deterministic rule). Every row must
    hold a valid solution if the solver reports validity."""
    df = pd.concat([pd.read_csv(EXPERIMENTS / rel, dtype={"size": str}) for rel in relpaths], ignore_index=True)
    for k, v in filters.items():
        df = df[df[k].astype(str) == str(v)]
    fields = pd.DataFrame([instance_fields(p) for p in df["instance"]], index=df.index)
    df = pd.concat([df, fields], axis=1)
    if "tie_break" in df:
        # cost-low was removed: it is identical to progress (every state of a level of the beam search has
        # u + cost = level, see the comparator in src/solvers/beam_search.cpp), so its runs are left out.
        df = df[df["tie_break"] != "cost-low"]
        df["seed"] = df["tie_break"].str.extract(r"random:(\d+)", expand=False).fillna(0).astype(int)
        df["rule"] = df["tie_break"].str.replace(r":\d+$", "", regex=True)
    if "valid" in df:
        assert (df["valid"] == 1).all(), "invalid solutions"
    return df.reset_index(drop=True)


def seed_mean(df, by, value="cost"):
    """Mean of `value` over the seeds, per instance and configuration `by` (list of columns)."""
    return df.groupby(by + GROUP + ["index"], sort=False)[value].mean().reset_index()


def set_totals(df, by, value="cost"):
    """Sum of the group means of `value` per set (rows) and configuration `by` (columns), with a "Total" row.
    The runs are averaged over the seeds first."""
    g = seed_mean(df, by, value).groupby(by + GROUP, sort=False)[value].mean().reset_index()
    t = g.groupby(["set"] + by)[value].sum().unstack(by)
    t = t.reindex([s for s in SETS if s in t.index]).rename(index=SETS)
    t.loc["Total"] = t.sum()
    return t


def group_means(df, by, value="cost", dataset="quadratic_buffer"):
    """Group means of `value` (seeds averaged) on one set: rows = groups (label), columns = configuration `by`, with
    a "Sum" row."""
    d = seed_mean(df[df["set"] == dataset], by, value)
    g = d.groupby(by + GROUP, sort=False)[value].mean().unstack(by)
    g.index = [label(c, s, sub) for _, sub, c, s in g.index]
    g = g.loc[sorted(g.index, key=_group_order)]
    g.loc["Sum"] = g.sum()
    return g


def per_seed_totals(df, by, value="cost"):
    """set_totals for each seed separately: columns (by..., seed)."""
    return set_totals(df, by + ["seed"], value)


def rel(table, ref):
    """Difference (%) of every column of `table` with column `ref`."""
    return table.sub(table[ref], axis=0).div(table[ref], axis=0) * 100


def label(colors, size, subset=""):
    s = f"{colors}_{size}x{size}" if str(size).isdigit() else f"{colors}_{size}"
    return f"{subset.split('-')[0][:3]}_{s}" if subset else s


def _group_order(lab):
    m = re.match(r"(?:(\w+?)_)?(\d+)_(\d+)(?:x(\d+))?$", lab)
    return (m[1] or "", int(m[2]), int(m[3]), int(m[4] or 0))


def scoreboard(a, b):
    """Per-instance comparison of two aligned Series of costs (lower is better): "better/equal/worse" of `a`, and
    the p-value of the paired Wilcoxon signed-rank test."""
    d = (a - b).to_numpy()
    p = wilcoxon(d, zero_method="wilcox").pvalue if np.any(d) else 1.0
    return f"{(d < 0).sum()}/{(d == 0).sum()}/{(d > 0).sum()}", p


def holm(pvalues):
    """Holm-adjusted p-values."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = run
    return adj


def bold_min(s):
    """Styler helper: the lowest value of a row or column in bold (lower cost is better)."""
    return ["font-weight: bold" if v == s.min() else "" for v in s]


def optima():
    """{instance path: optimal cost} from the A* runs (2x2 and 3x3). The exact 0-1 search on 2x2 is a cross-check: it
    gives the same optimum on all 120 instances (see the optimality section of benchmark.ipynb)."""
    return load("exact/astar_2x2.csv", "exact/astar_3x3.csv", optimal=1).set_index("instance")["cost"].to_dict()


def published_lutz2025():
    """Per-instance results of Lutz, Stappert et al. (C&IE 2025, replication package; copied in
    experiments/literature/lutz2025/) on the main set, as color changes (100 - reward): columns RL (all masks),
    greedy and Gurobi, index (colors, size, index). The SA column is a group mean and is left out."""
    df = pd.read_csv(EXPERIMENTS / "literature" / "lutz2025" / "ps_results_per_instance.csv")
    df["index"] = df.groupby(["num_of_colors", "buffer_size"]).cumcount()
    df = df.set_index(["num_of_colors", "buffer_size", "index"])
    out = 100 - df[["inv_gr_ft_gs", "Greedy", "gurobi_reward"]]
    out.columns = ["RL (all masks)", "Greedy", "Gurobi"]
    out.index.names = ["colors", "size", "index"]
    return out
