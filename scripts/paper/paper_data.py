"""Published results of Stappert, Lutz, Brammer and Neumann (EJOR 332(1), 2026) and its supplementary material.

The paper reports ARPD (%) relative to the best solution found by any method, not absolute values. Absolute group
means are recovered as  best = mean_greedy / (1 + ARPD_greedy)  using our literal reimplementation of their greedy
heuristics (greedy-paper solver), averaging the values implied by both greedies; other methods follow as
best * (1 + ARPD_method).

Order of every list: MAIN_GROUPS in utils.py (5_2x2, 5_3x3, 5_4x4, 10_2x2 ... 10_8x8, 15_2x2 ... 15_8x8).
"""

# Table F.1 (main set, 5 min): greedy, fill-rate greedy, RL with sampling (all masks), deterministic RL (all masks), SA.
TABLE_F1 = {
    "greedy": [33.6, 72.4, 101.5, 23.3, 41.6, 46.5, 64.5, 62.7, 76.9, 80.5, 15.7, 21.2, 38.6, 43.0, 50.4, 59.6, 55.2],
    "fill": [25.0, 39.4, 35.9, 16.3, 22.1, 19.7, 19.7, 7.8, 12.7, 2.6, 12.8, 11.0, 12.5, 12.1, 12.1, 17.1, 13.6],
    "rl": [2.9, 0.6, 0.0, 4.7, 0.2, 0.0, 0.0, 0.7, 4.4, 13.8, 4.5, 0.0, 0.5, 0.8, 4.4, 9.7, 25.2],
    "rl_det": [10.1, 15.4, 24.4, 10.9, 15.8, 26.4, 27.5, 33.7, 40.2, 62.1, 10.2, 11.7, 19.4, 23.6, 32.2, 37.4, 55.2],
    "sa": [32.7, 51.0, 65.8, 20.6, 29.4, 17.4, 25.8, 13.0, 10.2, 20.1, 15.4, 18.1, 20.5, 12.2, 5.5, 1.1, 2.7],
}

# Table F.2 (main set, 10 h for SA and Gurobi): ARPD of the 5-min RL with sampling relative to the best solution
# including the 10-h runs. best_10h = RL / (1 + ARPD).
TABLE_F2_RL = [5.3, 0.0, 0.0, 11.0, 0.0, 0.0, 5.8, 5.0, 18.3, 22.6, 11.9, 0.6, 0.5, 10.7, 14.1, 34.8, 66.2]

# Absolute anchor (Table H.1, deterministic RL trained for 10M steps, 8x8): 10 colors 31.7, 15 colors 48.1.
TABLE_H1_RL_8X8 = {10: 31.7, 15: 48.1}

# Tables F.3-F.5 (other sets, 5 min): greedy, fill-rate greedy, RL, SA.
OTHER_SETS = {
    "initially_filled_buffer": (
        [26.2, 58.5, 77.4, 18.6, 35.5, 44.0, 59.7, 61.3, 70.9, 69.7, 11.3, 19.4, 28.9, 39.4, 48.8, 56.2, 54.5],
        [18.3, 31.6, 26.1, 15.0, 18.8, 19.6, 21.7, 18.8, 17.3, 13.4, 7.4, 9.2, 11.8, 11.7, 14.3, 20.6, 15.5],
        [0.0, 0.0, 0.0, 1.8, 0.0, 0.0, 0.0, 0.8, 1.5, 0.0, 1.7, 0.0, 0.3, 1.4, 2.0, 7.8, 7.2],
        [18.3, 39.5, 50.2, 14.0, 21.2, 23.0, 23.8, 19.4, 19.6, 13.2, 8.1, 11.6, 12.1, 8.1, 15.0, 9.4, 1.2]),
    "exponential": (
        [22.7, 64.5, 76.8, 9.7, 34.6, 40.4, 49.4, 65.9, 68.2, 65.7, 11.6, 17.8, 28.8, 34.7, 49.0, 63.0, 63.6],
        [11.9, 28.3, 30.0, 4.3, 13.1, 10.3, 14.1, 12.8, 12.0, 1.7, 5.7, 6.1, 9.1, 10.8, 10.7, 13.8, 19.9],
        [1.1, 0.0, 0.0, 1.5, 0.2, 0.2, 0.0, 1.5, 0.4, 14.3, 3.2, 0.2, 2.1, 5.6, 9.9, 15.4, 23.7],
        [18.9, 41.6, 47.5, 4.4, 20.5, 10.3, 13.8, 16.1, 15.8, 16.9, 8.2, 8.6, 5.2, 2.8, 0.3, 0.0, 0.0]),
    "linear": (
        [25.6, 57.5, 80.5, 18.7, 30.2, 44.0, 63.1, 71.6, 68.5, 68.6, 13.4, 19.2, 26.6, 45.6, 54.8, 69.7, 75.3],
        [17.8, 29.6, 16.6, 12.4, 16.6, 13.0, 19.4, 10.4, 7.0, 3.5, 10.0, 5.5, 7.3, 14.7, 16.6, 21.1, 29.2],
        [0.5, 0.0, 0.0, 3.8, 0.0, 0.5, 0.0, 1.6, 2.0, 12.9, 5.5, 0.2, 1.7, 3.2, 13.0, 22.1, 33.8],
        [21.5, 46.1, 51.6, 12.8, 14.1, 13.3, 21.1, 16.3, 8.6, 16.5, 10.5, 9.3, 7.2, 10.7, 2.2, 0.0, 0.0]),
}

# Table 6 (rectangular buffers, 10 colors, 5 min): greedy, fill-rate greedy, RL, SA.
RECTANGULAR_SIZES = ["4x5", "4x6", "4x8", "5x6", "5x7", "5x8", "5x10", "6x4", "6x10", "7x8", "8x10"]
RECTANGULAR = (
    [50.6, 55.6, 64.4, 73.5, 75.5, 63.4, 63.1, 70.6, 61.2, 72.8, 61.1],
    [18.8, 15.0, 22.6, 20.6, 16.0, 15.4, 10.7, 19.6, 4.1, 4.2, 3.2],
    [1.2, 2.1, 8.6, 3.7, 1.3, 2.8, 0.3, 0.3, 3.9, 5.1, 17.2],
    [10.2, 7.7, 11.0, 13.3, 11.6, 9.7, 61.3, 21.9, 60.5, 15.9, 32.4],
)

# Folders of the imbalanced sets (the linear decay rate depends on the number of colors).
EXPONENTIAL_FOLDER = "imbalanced_color_distributions/exponential-decay_0.8"
LINEAR_FOLDER = {5: "imbalanced_color_distributions/linear-decay_0.08",
                 10: "imbalanced_color_distributions/linear-decay_0.02",
                 15: "imbalanced_color_distributions/linear-decay_0.008"}


def implied_main():
    """Group means of the paper on the main set implied by our reimplementation of their greedies (5 min: best of
    each greedy and their mean, RL with sampling, deterministic RL, SA; 10 h: best including SA and Gurobi), as a
    DataFrame indexed by group label."""
    import pandas as pd
    from utils import MAIN_GROUPS, label, load

    gr = load("greedy/greedy_paper_quadratic.csv")
    assert (gr["valid_greedy"] == 1).all() and (gr["valid_fill"] == 1).all()
    m = gr.groupby(["colors", "size"])[["greedy", "greedy_fill"]].mean()
    rows = {}
    for j, (c, b) in enumerate(MAIN_GROUPS):
        mg = m.loc[(c, str(b)), "greedy"] / (1 + TABLE_F1["greedy"][j] / 100)
        mf = m.loc[(c, str(b)), "greedy_fill"] / (1 + TABLE_F1["fill"][j] / 100)
        best = (mg + mf) / 2
        rl = best * (1 + TABLE_F1["rl"][j] / 100)
        rows[label(c, b)] = {"Best (greedy)": mg, "Best (fill-rate)": mf, "Best 5 min": best, "RL 5 min": rl,
                             "RL det.": best * (1 + TABLE_F1["rl_det"][j] / 100),
                             "SA 5 min": best * (1 + TABLE_F1["sa"][j] / 100),
                             "Best 10 h": rl / (1 + TABLE_F2_RL[j] / 100)}
    return pd.DataFrame(rows).T


def implied_other():
    """Group means of the paper (5 min) on the other sets implied by both greedies (best, RL, SA), as a DataFrame
    with index (set, group label) and the columns of implied_main."""
    import pandas as pd
    from utils import MAIN_GROUPS, label, load

    gr = load("greedy/greedy_paper_other_sets.csv")
    assert (gr["valid_greedy"] == 1).all() and (gr["valid_fill"] == 1).all()
    folder = gr["instance"].str.split("/").str[2:-1].str.join("/")
    m = gr.assign(folder=folder).groupby(["folder", "colors", "size"])[["greedy", "greedy_fill"]].mean()
    tables = [("Initially filled", lambda c: "initially_filled_buffer", MAIN_GROUPS,
               OTHER_SETS["initially_filled_buffer"]),
              ("Imbalanced (exponential)", lambda c: EXPONENTIAL_FOLDER, MAIN_GROUPS, OTHER_SETS["exponential"]),
              ("Imbalanced (linear)", lambda c: LINEAR_FOLDER[c], MAIN_GROUPS, OTHER_SETS["linear"]),
              ("Rectangular", lambda c: "rectangular_buffer", [(10, r) for r in RECTANGULAR_SIZES], RECTANGULAR)]
    rows = {}
    for name, fold, groups, tab in tables:
        for j, (c, b) in enumerate(groups):
            mg = m.loc[(fold(c), c, str(b)), "greedy"] / (1 + tab[0][j] / 100)
            mf = m.loc[(fold(c), c, str(b)), "greedy_fill"] / (1 + tab[1][j] / 100)
            best = (mg + mf) / 2
            rows[(name, label(c, b))] = {"Best (greedy)": mg, "Best (fill-rate)": mf, "Best 5 min": best,
                                         "RL 5 min": best * (1 + tab[2][j] / 100),
                                         "SA 5 min": best * (1 + tab[3][j] / 100)}
    return pd.DataFrame(rows).T
