"""Generates the figures of the visual guide (docs/visual_guide.md) in docs/figures/.

Usage (from the repository root, after building):  python scripts/utils/guide_figures.py [--out docs/figures]

The solutions drawn are computed with build/paintshop (written with --solution-out, then replayed and checked), and the
charts of results read the stored results in experiments/ with the helpers of the scripts of the paper
(scripts/paper/utils.py; means per instance, as in the paper). Rerunning the script rewrites the same files.
"""
import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

import plot_solution as ps
from plot_solution import INK, INK2, AXIS

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "build" / "paintshop"
sys.path.insert(0, str(ROOT / "scripts"))
import settings  # noqa: E402  (paths: settings.env / settings.local.env)

# Helpers of the scripts of the paper (scripts/paper/utils.py), loaded under another name.
_spec = importlib.util.spec_from_file_location("paper_utils", ROOT / "scripts" / "paper" / "utils.py")
nbu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nbu)

DATA = Path(settings.DATA_DIR)
EXAMPLE = "instances/stappert2026/quadratic_buffer/instance_5_3_100_0.mix"  # 5 colors, 3 lanes of 3 cars
TOY = "3 3\n2 2\n1 2 1 2 1 2\n"  # 6 cars of 2 colors, 2 lanes of 2 cars
ACCENT = "#257de0"  # proposed method; sequential ramp of the same hue below
ACCENT_LIGHT = "#b6d5f8"
DIMMED = "#9c9c9c"  # the other methods
N_GROUPS = 79  # groups of ten instances in the benchmark


def solve(instance, solver, *options):
    """Runs a solver of build/paintshop on an instance; returns the instance and the replay of its solution."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "solution.csv")
        subprocess.run([str(BIN), solver, str(instance), *options, "--solution-out", out], check=True,
                       capture_output=True, text=True)
        inst = ps.read_instance(instance)
        return inst, ps.replay(inst, ps.read_solution(out))


def canvas(x0, x1, y0, y1, unit=0.27):
    """A figure whose axes fill it, in data units of `unit` inches (one car = one unit), with y pointing up."""
    fig = plt.figure(figsize=((x1 - x0) * unit, (y1 - y0) * unit))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_axis_off()
    return fig, ax


def arrow(ax, a, b, rad=0.0, color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=color, lw=1.2,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


# --------------------------------------------------------------------------------------------------------------------
# The problem

def fig_problem():
    """One moment of the process: input sequence, buffer, output, and the two operations."""
    C = 3
    fig, ax = canvas(-0.7, 27.0, -0.75, 9.0)
    ax.text(-0.42, 8.45, "input sequence (next car first)", ha="left", va="center", color=INK2)
    ps.draw_cars(ax, 0, 7.55, [2, 3, 3, 1, 2, 1, 1, 3], C)
    lanes = [[1, 1, 3], [3, 2], [1, 2, 2, 3]]  # front first
    ys = [5.35, 4.15, 2.95]
    for i, (content, y) in enumerate(zip(lanes, ys)):
        ax.text(1.3, y, f"lane {i}", ha="right", va="center", color=INK2)
        ps.draw_lane(ax, 2, y, 5, content, C)
    ax.text(2, 2.12, "back", ha="center", va="center", color=INK2, fontsize=7.5)
    ax.text(6, 2.12, "front", ha="center", va="center", color=INK2, fontsize=7.5)
    out = [3, 3, 1, 1, 1, 2]
    ps.draw_cars(ax, 2, 0.75, out, C)
    ps.draw_slot(ax, 8, 0.75)
    ax.text(1.58, -0.25, "output to the paint shop (first car first)", ha="left", va="center", color=INK2)
    ax.text(8.75, 0.75, f"{ps.color_changes(out)} color changes so far", ha="left", va="center", color=INK2)
    # S: the next car to the back of lane 0; R: the front car of lane 2 to the output.
    arrow(ax, (0.15, 7.08), (2.85, 5.85), rad=0.35)
    ax.text(1.1, 6.15, "S", ha="center", va="center", fontsize=11, fontweight="bold")
    arrow(ax, (6.5, 2.95), (7.9, 1.25), rad=-0.35)
    ax.text(7.8, 2.3, "R", ha="center", va="center", fontsize=11, fontweight="bold")
    notes = [("S", "store the next car at the back of a lane that is not full"),
             ("R", "send the car at the front of a lane to the paint shop"),
             ("", "goal: as few color changes as possible in the output"),
             ("", "(the first car counts as one)")]
    for k, (op, text) in enumerate(notes):
        y = [6.35, 5.35, 4.25, 3.55][k]
        ax.text(11.0, y, op, ha="left", va="center", fontsize=10, fontweight="bold")
        ax.text(11.8, y, text, ha="left", va="center", color=INK if op else INK2)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# Worked example

def fig_worked_example(inst, rep):
    """Every decision of a small solution, one row per decision, with the forced retrievals it triggers."""
    C, N = inst.colors, len(inst.seq)
    # Group the operations: a decision (a store, or a retrieval that changes the color) and the forced retrievals
    # (same color as the last car painted, so free) that follow it.
    rows = [{"decision": "start", "forced": [], "step": None}]
    for s in rep.steps:
        if s.op == "R" and not s.change:
            rows[-1]["forced"].append(s)
        else:
            rows.append({"decision": s, "forced": [], "step": s})
    for r in rows:  # state after the decision and its forced retrievals
        last = r["forced"][-1] if r["forced"] else r["step"]
        r["state"] = last
    x_dec, x_forced, x_in, x_l0, x_out, x_u = 0.9, 8.0, 13.6, 20.6, 26.6, 33.6
    lane_x = [x_l0 + 3.0 * i for i in range(len(inst.capacity))]
    n = len(rows)
    fig, ax = canvas(-0.6, 38.4, -1.75, n + 0.55, unit=0.25)
    ax.set_ylim(n + 0.55, -1.75)  # rows from the top
    head = -1.0
    for x, text, ha in [(x_dec, "decision", "left"), (x_forced, "then forced (free)", "left"),
                        (x_in - 0.45, "input (next car first)", "left"),
                        (x_out - 0.45, "output (first car first)", "left"), (x_u, "u", "center"),
                        (x_u + 1.7, "cost", "center"), (x_u + 3.6, "u + cost", "center")]:
        ax.text(x, head, text, ha=ha, va="center", color=INK2, fontsize=8)
    for i, x in enumerate(lane_x):
        ax.text(x + (inst.capacity[i] - 1) / 2, head, f"lane {i}", ha="center", va="center", color=INK2, fontsize=8)
    ax.plot([-0.4, 38.2], [-0.5, -0.5], color=AXIS, lw=0.8)

    def describe(s):
        if s.op == "S":
            return f"store in lane {s.lane}"
        return f"retrieve from lane {s.lane}"

    for k, r in enumerate(rows):
        y = k
        s = r["state"]
        ax.text(0.35, y, str(k), ha="right", va="center", color=INK2, fontsize=8)
        ax.text(x_dec, y, "start" if s is None else describe(r["decision"]), ha="left", va="center", fontsize=8.5)
        ax.text(x_forced, y, ", ".join(describe(f) for f in r["forced"]) or "", ha="left", va="center",
                fontsize=8.5, color=INK)
        u = 0 if s is None else s.u
        cost = 0 if s is None else s.cost
        lanes = rep.initial if s is None else s.lanes
        ps.draw_cars(ax, x_in, y, inst.seq[u:], C, size=0.78, fontsize=7.5)
        for i, x in enumerate(lane_x):
            ps.draw_lane(ax, x, y, inst.capacity[i], [rep.color[c] for c in lanes[i]], C, size=0.78, fontsize=7.5)
        done = next(j for j, t in enumerate(rep.steps) if t is s) + 1 if s is not None else 0
        painted = [rep.color[t.car] for t in rep.steps[:done] if t.op == "R"]
        ps.draw_cars(ax, x_out, y, painted, C, size=0.78, fontsize=7.5)
        ax.text(x_u, y, str(u), ha="center", va="center", fontsize=8.5)
        ax.text(x_u + 1.7, y, str(cost), ha="center", va="center", fontsize=8.5)
        ax.text(x_u + 3.6, y, str(u + cost), ha="center", va="center", fontsize=8.5, fontweight="bold")
        assert u + cost == k  # every decision adds one to u (store) or to the cost (retrieval with a change)
    assert len(rep.output()) == N and rows[-1]["state"].cost == ps.color_changes(rep.output())
    ax.text(-0.4, n + 0.1, "lanes are drawn with the back on the left and the front on the right", ha="left",
            va="center", color=INK2, fontsize=7.5)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# Score of the beam search

def fig_score():
    """A state of the search with the two parts of its guide: the fragmentation bound and the within-lane color changes."""
    C = 5
    remaining = [5, 1, 4, 2, 5, 2]
    lanes = [[1, 1, 2, 1], [2, 3, 3], [3, 1, 2, 2]]  # front first
    out = [1, 1, 3, 2, 2, 5, 3, 1, 4, 4]
    cur, cost = out[-1], ps.color_changes(out)
    h = ps.fragmentation_bound(C, remaining, cur, lanes)
    tr = ps.lane_transitions(lanes)
    assert all(d[0] != cur for d in lanes)  # no forced retrieval left
    assert (cost, h, tr) == (7, 5, 5)  # the values explained in docs/visual_guide.md
    fig, ax = canvas(-0.7, 30.0, -1.6, 9.0)
    ax.text(-0.42, 8.35, "remaining input (next car first)", ha="left", va="center", color=INK2)
    ps.draw_cars(ax, 0, 7.45, remaining, C)
    ys = [5.0, 3.3, 1.6]
    cap = 5
    for i, (content, y) in enumerate(zip(lanes, ys)):
        ax.text(1.3, y, f"lane {i}", ha="right", va="center", color=INK2)
        ps.draw_lane(ax, 2, y, cap, content, C)
        xs = [2 + cap - 1 - k for k in range(len(content))]  # x of each car, front first
        marks = [(xs[k] + xs[k + 1]) / 2 for k in range(len(content) - 1) if content[k] != content[k + 1]]
        for x in marks:
            ax.plot([x], [y - 0.66], marker="^", ms=5, color=INK, lw=0)
        n = len(marks)
        ax.text(7.0, y, f"{n} change{'s' if n != 1 else ''}", ha="left", va="center", color=INK2)
    # The two separate blocks of color 1 in lane 0.
    y = ys[0] + 0.6
    for a, b in [(4.6, 6.4), (2.6, 3.4)]:
        ax.plot([a, a, b, b], [y - 0.08, y + 0.08, y + 0.08, y - 0.08], color=INK, lw=1)
    ax.text(3.0, y + 0.5, "two blocks of color 1", ha="left", va="center", fontsize=8)
    ps.draw_cars(ax, 0, -0.35, out, C)
    ax.text(-0.42, -1.25, f"output so far: {cost} color changes, last color {cur}", ha="left", va="center",
            color=INK2)
    # The score.
    x = 11.9
    ax.text(x, 7.45, "score of a state (lower is better)", ha="left", va="center", color=INK2)
    ax.text(x, 6.45, "f  =  cost  +  h  +  0.4 × tr", ha="left", va="center", fontsize=12)
    rows = [(f"cost = {cost}", "color changes so far"),
            (f"h = {h}", "fragmentation bound: changes still needed"),
            (f"tr = {tr}", "color changes within the lanes (▲)")]
    for k, (a, b) in enumerate(rows):
        yy = 5.0 - 1.0 * k
        ax.text(x, yy, a, ha="left", va="center", fontsize=10)
        ax.text(x + 3.6, yy, b, ha="left", va="center", color=INK2)
    ax.text(x, 1.6, f"f  =  {cost} + {h} + 0.4 × {tr}  =  {cost + h + 0.4 * tr:g}", ha="left", va="center",
            fontsize=12)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# A real instance: input and outputs, and a whole solution over time

def fig_input_vs_output(inst, outputs):
    """The input sequence and the outputs of the methods as blocks of one color: one block per color change."""
    C = inst.colors
    rows = [("Input order: what the paint shop would get without a buffer", inst.seq)] + outputs
    pitch = 6.3
    fig, ax = canvas(-1.0, 116.0, -3.9, pitch * len(rows) - 1.2, unit=0.083)
    for k, (label, seq) in enumerate(rows):
        y = pitch * (len(rows) - 1 - k) + 0.3
        ax.text(0, y + 2.45, label, ha="left", va="center", fontsize=8.5)
        ps.draw_blocks(ax, 0, y, seq, C, height=2.5, gap=0.32, fontsize=6)
        ax.text(101.6, y, f"{ps.color_changes(seq)} changes", ha="left", va="center", color=INK2, fontsize=8.5)
    ps.draw_color_key(ax, 7.4, -2.4, C, size=2.3, pitch=3.1, fontsize=6.5)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# Rolling horizon of RH-DP (Epping, 2004)

def fig_epping_windows(n_cars=100, window=6, shown=6):
    """The windows of the rolling-horizon DP: each one plans `window` cars and executes the first half."""
    starts = []
    u = 0
    while True:
        starts.append(u)
        if u + window >= n_cars:
            break
        u += max(1, window // 2)
    fig, ax = plt.subplots(figsize=(8.0, 2.6))
    hgt = 0.5
    for k, u0 in enumerate(starts[:shown]):
        y = k
        ax.add_patch(Rectangle((u0 + window // 2 + 0.08, y - hgt / 2), window - window // 2 - 0.08, hgt,
                               facecolor=ACCENT_LIGHT, edgecolor="none"))
        ax.add_patch(Rectangle((u0, y - hgt / 2), window // 2 - 0.08, hgt, facecolor=ACCENT, edgecolor="none"))
    ax.set_xlim(0, starts[shown - 1] + window + 0.5)
    ax.set_ylim(shown - 0.4, -0.9)
    ax.set_yticks(range(shown), [f"window {k + 1}" for k in range(shown)])
    ax.set_xticks(range(0, starts[shown - 1] + window + 1, 3))
    ax.set_xlabel("cars of the input sequence stored")
    ax.tick_params(axis="y", length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x", color="#e7e7e7", lw=0.6)
    ax.set_axisbelow(True)
    handles = [Rectangle((0, 0), 1, 1, color=ACCENT), Rectangle((0, 0), 1, 1, color=ACCENT_LIGHT)]
    ax.legend(handles, [f"executed (first {window // 2} cars)", f"planned only (the next {window - window // 2})"],
              loc="lower right", frameon=False, fontsize=8, ncol=2, bbox_to_anchor=(1.0, 0.99))
    fig.suptitle(f"Rolling horizon of RH-DP (window {window})", x=0.012, ha="left", fontsize=9.5, color=INK)
    fig.tight_layout()
    assert len(starts) == 33  # windows for 100 cars, as reported by `paintshop epping` (column `windows`)
    return fig


# --------------------------------------------------------------------------------------------------------------------
# Results (stored in experiments/)

def results():
    """Mean color changes per instance on the four sets (the metric of the paper), and the ablation (%)."""
    greedy = nbu.load("greedy/greedy_paper_quadratic.csv", "greedy/greedy_paper_other_sets.csv")
    ep = nbu.load("epping/epping_benchmark.csv", select="bound", window=6, max_states=50000)
    beam = nbu.load("beam/beam_quadratic.csv", "beam/beam_other_sets.csv")
    totals = {
        "Greedy (Stappert et al.)": nbu.set_totals(greedy, ["solver"], "greedy").loc["Total"].iloc[0],
        "Fill-rate greedy (Stappert et al.)": nbu.set_totals(greedy, ["solver"], "greedy_fill").loc["Total"].iloc[0],
        "RH-DP (bound, window 6)": nbu.set_totals(ep, ["select"]).loc["Total"].iloc[0],
    }
    bt = nbu.set_totals(beam, ["beta"]).loc["Total"]
    totals["LCBS, β = 1,000"] = bt[1000]
    totals["LCBS, β = 10,000"] = bt[10000]
    totals = {k: v / N_GROUPS for k, v in totals.items()}  # sum of the group means / number of groups
    abl = nbu.load("ablation/beam_ablation.csv", "beam/beam_quadratic.csv", "beam/beam_other_sets.csv", beta=1000)
    abl["variant"] = abl["guide"] + ", w=" + abl["tr_weight"].astype(str)
    at = nbu.set_totals(abl, ["variant"]).loc["Total"]
    full = at["frag, w=0.4"]
    names = {"none, w=0.0": "cost only (no bound, no within-lane changes)",
             "frag, w=0.0": "no within-lane changes (w = 0)",
             "frag, w=0.001": "within-lane changes only to break ties (w = 0.001)",
             "none, w=0.4": "no bound (cost + 0.4 × tr)",
             "lb, w=0.4": "simpler bound (colors left)"}
    ablation = {names[v]: 100 * (at[v] - full) / full for v in names}
    return totals, ablation


def hbars(labels, values, colors, fmt, title, width=7.6):
    fig, ax = plt.subplots(figsize=(width, 0.42 * len(labels) + 0.75))
    y = range(len(labels))
    ax.barh(y, values, height=0.5, color=colors)
    for yi, v in zip(y, values):
        ax.text(v + max(values) * 0.012, yi, fmt(v), ha="left", va="center", fontsize=8.5)
    ax.set_yticks(list(y), labels)
    ax.set_ylim(len(labels) - 0.5, -0.6)
    ax.set_xlim(0, max(values) * 1.16)
    ax.tick_params(axis="y", length=0, labelcolor=INK)
    ax.set_xticks([])
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(AXIS)
    fig.suptitle(title, x=0.012, ha="left", fontsize=9.5, color=INK)
    fig.tight_layout()
    return fig


def fig_methods(totals):
    labels = list(totals)
    return hbars(labels, [totals[k] for k in labels], [ACCENT if "LCBS" in k else DIMMED for k in labels],
                 lambda v: f"{v:.1f}",
                 "Mean color changes per instance on the 790 instances (lower is better)")


def fig_ablation(ablation):
    labels = sorted(ablation, key=lambda k: -ablation[k])
    return hbars(labels, [ablation[k] for k in labels], ACCENT, lambda v: f"+{v:.1f} %",
                 "Increase in total color changes when part of the score is removed (β = 1,000)")


def main():
    ap = argparse.ArgumentParser(description="Generate the figures of docs/visual_guide.md.")
    ap.add_argument("--out", default=str(ROOT / "docs" / "figures"))
    a = ap.parse_args()
    if not BIN.exists():
        sys.exit(f"binary not found: {BIN} (build first, see README)")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        toy = Path(tmp) / "toy.mix"
        toy.write_text(TOY)
        toy_inst, toy_rep = solve(toy, "beam")
    example = DATA / EXAMPLE
    inst, beam = solve(example, "beam")
    _, epping = solve(example, "epping", "--select", "bound")
    optimum = {r["instance"]: int(r["cost"]) for _, r in nbu.load("exact/astar_3x3.csv", optimal=1).iterrows()}
    best = ps.color_changes(beam.output())
    is_opt = ": optimal (proved by the A*)" if optimum.get(EXAMPLE) == best else ""
    totals, ablation = results()

    figures = {
        "problem.svg": lambda: fig_problem(),
        "worked_example.svg": lambda: fig_worked_example(toy_inst, toy_rep),
        "score.svg": lambda: fig_score(),
        "input_vs_output.svg": lambda: fig_input_vs_output(inst, [
            ("RH-DP: rolling-horizon DP (bound, window 6)", epping.output()),
            (f"LCBS (β = 1,000){is_opt}", beam.output())]),
        "buffer_timeline.svg": lambda: ps.plot_timeline(
            inst, beam, f"An LCBS solution (β = 1,000) of {os.path.basename(EXAMPLE)}"),
        "epping_windows.svg": lambda: fig_epping_windows(),
        "methods.svg": lambda: fig_methods(totals),
        "ablation.svg": lambda: fig_ablation(ablation),
    }
    with plt.rc_context(ps.STYLE):
        for name, make in figures.items():
            ps.save(make(), out / name)
            print(out / name)
    for k, v in totals.items():
        print(f"  {k}: {v:.1f}")
    for k, v in ablation.items():
        print(f"  {k}: +{v:.1f} %")


if __name__ == "__main__":
    main()
