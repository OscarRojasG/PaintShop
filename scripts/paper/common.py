"""Definitions shared by the scripts that generate the tables, the figure data and the numbers quoted in the paper.

All the results are read from experiments/ with the helpers in utils.py; the values published by Stappert et al. are
in paper_data.py. Costs are aggregated as in the paper: runs are averaged over the seeds of the random
tie-break (calibration only), then over the ten instances of each group; the mean per instance of a set is the mean
of its group means (every group has ten instances).
"""
from functools import lru_cache

import pandas as pd

from paper_data import implied_main, implied_other  # noqa: F401
from utils import (GROUP, SETS, holm, instance_fields, load, optima, published_lutz2025,  # noqa: F401
                   scoreboard, seed_mean, set_totals)

# Methods of the comparison tables, in the order of the paper.
METHODS = ["RL", "VBS", "RH-DP", "LCBS 1k", "LCBS 10k"]
# Blocks of the comparison tables: the four sets, with the two color distributions of the imbalanced set apart.
BLOCKS = ["Main", "Initially filled", "Imbalanced, exponential", "Imbalanced, linear", "Rectangular"]
SQUARE_BLOCKS = BLOCKS[:4]
# The four sets, and the number of groups (ten instances each) of each set and of the whole benchmark.
SET_NAMES = list(SETS.values())
N_GROUPS = {"Main": 17, "Initially filled": 17, "Imbalanced": 34, "Rectangular": 11, "Total": 79}
# Selected configurations (Section 6.1).
LCBS = {"guide": "frag", "tr_weight": 0.4, "tie_break": "fill"}
RHDP = {"select": "bound", "window": 6, "max_states": 50000}
# Time limit of the methods of Stappert et al. (s per instance and method).
PUBLISHED_TIME = 300


# ---------------------------------------------------------------- groups and blocks

def group_key(colors, size):
    """Label of a group: '10_4x4' for square buffers, '10_4x5' for rectangular ones."""
    return f"{colors}_{size}x{size}" if str(size).isdigit() else f"{colors}_{size}"


def group_order(groups):
    """Groups sorted as in the paper: by colors, lanes and lane capacity."""
    def k(g):
        c, s = g.split("_")
        lanes, cap = s.split("x")
        return int(c), int(lanes), int(cap)
    return sorted(groups, key=k)


def with_groups(df):
    """Copy of a DataFrame of runs (with the fields of load()) with its block and group."""
    df = df.copy()
    name = {"quadratic_buffer": "Main", "initially_filled_buffer": "Initially filled",
            "rectangular_buffer": "Rectangular"}
    dist = df["subset"].str.split("-").str[0]
    df["block"] = df["set"].map(name).where(df["set"] != "imbalanced_color_distributions", "Imbalanced, " + dist)
    df["group"] = [group_key(c, s) for c, s in zip(df["colors"], df["size"])]
    return df


def set_of(block):
    """Set of a block ('Imbalanced, linear' -> 'Imbalanced')."""
    return block.split(",")[0]


# ---------------------------------------------------------------- results of the benchmark

def lcbs_runs(*files, **config):
    """Runs of LCBS on the benchmark with the selected configuration (or the given changes to it)."""
    cfg = {**LCBS, **config}
    return with_groups(load(*files, **cfg))


@lru_cache(maxsize=None)
def benchmark():
    """Per-instance results of RH-DP, LCBS 1k and LCBS 10k (columns cost and time, index method and GROUP + index,
    with block and group), and the group means of every method of the comparison tables (index block, group)."""
    lcbs = lcbs_runs("beam/beam_quadratic.csv", "beam/beam_other_sets.csv")
    rhdp = with_groups(load("epping/epping_benchmark.csv", **RHDP))
    runs = pd.concat([rhdp.assign(method="RH-DP"),
                      lcbs[lcbs["beta"] == 1000].assign(method="LCBS 1k"),
                      lcbs[lcbs["beta"] == 10000].assign(method="LCBS 10k")])
    assert runs.groupby("method").size().eq(790).all()
    runs = runs[["method"] + GROUP + ["index", "block", "group", "instance", "cost", "time"]]

    published = implied_main()
    published.index = pd.MultiIndex.from_product([["Main"], published.index])
    other = implied_other().rename(index={"Imbalanced (exponential)": "Imbalanced, exponential",
                                          "Imbalanced (linear)": "Imbalanced, linear"})
    published = pd.concat([published, other])[["RL 5 min", "Best 5 min"]]
    published.columns = ["RL", "VBS"]
    ours = runs.groupby(["method", "block", "group"])["cost"].mean().unstack("method")
    means = pd.concat([published, ours], axis=1)[METHODS].rename_axis(["block", "group"])
    assert len(means) == 79 and means.notna().all().all()
    return runs, means


def vbs_10h():
    """Group means of VBS (10 h) on the main set (index group)."""
    return implied_main()["Best 10 h"]


def block_means(means):
    """Mean per instance of each block, of each set and of the whole benchmark (rows), per column."""
    by_block = means.groupby(level="block", sort=False).mean().reindex(BLOCKS)
    by_set = means.groupby(lambda k: set_of(k[0])).mean().reindex(SET_NAMES)
    return by_block, by_set, means.mean()


# ---------------------------------------------------------------- formatting

def pct(a, b):
    """Relative difference of a with respect to b (%)."""
    return 100 * (a / b - 1)


def span(values, digits=1, unit=""):
    """'min--max' of some values, rounded."""
    lo, hi = min(values), max(values)
    return f"{lo:.{digits}f}–{hi:.{digits}f}{unit}"


def buffer_tex(size):
    """$4\\times4$ or $4\\times5$."""
    s = str(size)
    lanes, cap = (s, s) if s.isdigit() else s.split("x")
    return f"${lanes}\\times{cap}$"


def tex_row(cells, values, fmt="{:.1f}", bold=True):
    """One row of a LaTeX table: the given cells, then the values, with the lowest one in bold."""
    vals = [fmt.format(v) if pd.notna(v) else "--" for v in values]
    if bold:
        best = min(round(v, 1) for v in values if pd.notna(v))
        vals = [f"\\textbf{{{s}}}" if pd.notna(v) and round(v, 1) == best else s for s, v in zip(vals, values)]
    return " & ".join(cells + vals) + " \\\\\n"


class Numbers:
    """The numbers quoted in the text of the paper, grouped by the section that quotes them."""

    def __init__(self):
        self.lines = []

    def section(self, title):
        self.lines.append(f"\n## {title}\n")

    def add(self, label, value):
        self.lines.append(f"{label}: {value}\n")

    def text(self):
        return "Numbers quoted in the paper, by section (generated by scripts/paper/make_paper.py).\n" + \
            "".join(self.lines)
