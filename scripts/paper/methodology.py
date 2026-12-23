"""Section 5 (experimental methodology): checks of the group means recovered from Stappert et al. and of the timing
protocol of the quality/time curves."""
import pandas as pd

from common import LCBS, implied_main, implied_other, load, pct, published_lutz2025, span
from paper_data import TABLE_H1_RL_8X8


def run(num):
    num.section("5 Experimental methodology")
    cols = ["Best (greedy)", "Best (fill-rate)", "Best 5 min"]
    best = pd.concat([implied_main()[cols], implied_other()[cols]])
    gap = (best["Best (greedy)"] - best["Best (fill-rate)"]).abs()
    num.add("best of a group implied by the two greedy heuristics, mean difference per group (changes; %)",
            f"{gap.mean():.1f}; {(100 * gap / best['Best 5 min']).mean():.1f}")

    main = implied_main()
    num.add("deterministic RL, 8x8 buffers: implied vs absolute (Table H.1) (%)",
            ", ".join(f"{c} colors {pct(main.loc[f'{c}_8x8', 'RL det.'], v):.1f}" for c, v in TABLE_H1_RL_8X8.items()))
    pub = published_lutz2025().groupby(["colors", "size"])["RL (all masks)"].mean()
    pub.index = [f"{c}_{s}x{s}" for c, s in pub.index]
    rl = main.loc[pub.index, "RL 5 min"]
    num.add("RL, main set: per-instance published results (C&IE) vs implied group means (%): range; total",
            f"{span(pct(pub, rl))}; {pct(pub.sum(), rl.sum()):.1f}")

    curve = load("beam/quality_time_all_sets.csv", **LCBS).groupby("beta")["time"].mean()
    timed = pd.concat([load("beam/beam_small_widths.csv", **LCBS),
                       load("beam/beam_quadratic.csv", "beam/beam_other_sets.csv", **LCBS)])
    timed = timed.groupby("beta")["time"].mean()
    widths = [b for b in curve.index if b in timed.index]
    num.add("LCBS, time with 20 runs in parallel vs one at a time (%), by width",
            ", ".join(f"{b} {pct(curve[b], timed[b]):.1f}" for b in widths))
