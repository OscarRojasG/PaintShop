"""Drawings of paint shop instances and solutions (multi-lane FIFO buffer, fully flexible variant).

As a command-line tool, draws a solution over time: every car as it is stored, waits in its lane and leaves the buffer.

    python scripts/utils/plot_solution.py <instance.mix> <solution.csv> [-o figure.svg] [--title TEXT]

The solution file is the one written by `build/paintshop beam|epping ... --solution-out FILE` (CSV with the header
"op,lane" and one row per operation, including the forced greedy retrievals: S stores the next car of the input
sequence in `lane`, R retrieves the front car of `lane`; lanes from 0). It is replayed and checked as
`build/paintshop verify` does. The drawing helpers are also used by scripts/utils/guide_figures.py, which generates the
figures of docs/visual_guide.md.
"""
import argparse
import csv
import os
from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

# Colors of the cars. Up to five colors: five hues that stay distinguishable in every pair, also under protanopia and
# deuteranopia, so that any two colors can sit side by side. Six to eight colors: eight hues, distinguishable when
# side by side in a fixed order only. Beyond eight, the eight hues repeat with a hatch. The number of the color is
# printed on every car (or block of cars) large enough to hold it, so the colors never have to be told apart by hue
# alone.
HUES_5 = ["#257de0", "#00b894", "#f2a600", "#008a17", "#ec4647"]
HUES_8 = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
HATCHES = ["", "////", "\\\\\\\\", "xxxx"]
YELLOW = "#f2a600"  # the only hue that takes dark text

INK = "#191919"  # primary text
INK2 = "#666666"  # secondary text (notes, axis labels)
EMPTY = "#e7e7e7"  # empty slot of a lane
AXIS = "#c2c2c2"  # baselines and axis lines
SURFACE = "#ffffff"

STYLE = {
    "font.size": 9,
    "font.family": "DejaVu Sans",
    "axes.edgecolor": AXIS,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "text.color": INK,
    "figure.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "svg.hashsalt": "paintshop",  # stable element ids: regenerating a figure rewrites the same file
}


@dataclass
class Instance:
    path: str
    colors: int  # C (colors are numbered 1..C)
    capacity: list  # capacity of each lane
    seq: list  # input sequence of colors
    init: list  # initial content of each lane, front first


def read_instance(path):
    """Reads a .mix file, like read_instance in src/core/instance.cpp: number of cars of each color, capacities, input
    sequence, then the initial content of each lane (zeros are padding)."""
    with open(path) as f:
        rows = [[int(x) for x in line.split()] for line in f if line.strip()]
    if len(rows) < 3:
        raise ValueError(f"malformed instance file: {path}")
    capacity = rows[1]
    init = [[x for x in (rows[3 + i] if 3 + i < len(rows) else []) if x > 0] for i in range(len(capacity))]
    return Instance(str(path), len(rows[0]), capacity, rows[2], init)


def read_solution(path):
    """Operations of a solution file: a list of ('S' | 'R', lane)."""
    with open(path, newline="") as f:
        return [(r["op"], int(r["lane"])) for r in csv.DictReader(f)]


@dataclass
class Step:
    op: str  # 'S' (store) or 'R' (retrieve)
    lane: int
    car: int  # the car stored or retrieved (see Replay.color)
    change: bool  # a retrieval that changes the color (it costs one color change)
    lanes: list  # cars in every lane after the operation, front first
    u: int  # cars of the input sequence stored so far
    cost: int  # color changes so far


@dataclass
class Replay:
    color: list  # color of every car: cars 0..N-1 are the input sequence, then the initial content of the lanes
    initial: list  # cars in every lane before the first operation, front first
    steps: list  # one Step per operation

    def output(self):
        """Colors of the cars in the order they left the buffer."""
        return [self.color[s.car] for s in self.steps if s.op == "R"]


def replay(inst, moves):
    """Replays the operations exactly as given and checks every constraint, like evaluate_solution in
    src/core/solution.cpp. Raises ValueError if the solution is infeasible."""
    color = list(inst.seq)
    lanes = []
    for content in inst.init:
        lanes.append(list(range(len(color), len(color) + len(content))))
        color += content
    initial = [list(d) for d in lanes]
    u = cost = cur = 0
    steps = []
    for t, (op, i) in enumerate(moves):
        if not 0 <= i < len(lanes):
            raise ValueError(f"step {t}: lane out of range")
        change = False
        if op == "S":
            if u >= len(inst.seq):
                raise ValueError(f"step {t}: store with an empty input")
            if len(lanes[i]) >= inst.capacity[i]:
                raise ValueError(f"step {t}: store in a full lane")
            car = u
            lanes[i].append(car)
            u += 1
        elif op == "R":
            if not lanes[i]:
                raise ValueError(f"step {t}: retrieve from an empty lane")
            car = lanes[i].pop(0)
            change = color[car] != cur
            cost += change
            cur = color[car]
        else:
            raise ValueError(f"step {t}: unknown operation {op}")
        steps.append(Step(op, i, car, change, [list(d) for d in lanes], u, cost))
    if u < len(inst.seq) or any(lanes):
        raise ValueError("not every car went through the buffer")
    return Replay(color, initial, steps)


def color_changes(colors):
    """Color changes of a sequence (the first car counts as a change)."""
    return sum(1 for k, c in enumerate(colors) if k == 0 or c != colors[k - 1])


def runs(colors):
    """Blocks of consecutive equal colors: a list of (first index, length, color)."""
    out = []
    for k, c in enumerate(colors):
        if out and out[-1][2] == c:
            out[-1][1] += 1
        else:
            out.append([k, 1, c])
    return [tuple(r) for r in out]


def fragmentation_bound(ncolors, remaining, cur, lanes):
    """Fragmentation bound of src/core/bounds.hpp: sum over the colors of the largest number of blocks of the color in
    one lane, plus one for every color that only remains in the input and differs from the current color `cur`.
    `lanes`: colors in every lane, front first; `remaining`: colors of the input not stored yet."""
    lb = 0
    for c in range(1, ncolors + 1):
        mx = max(sum(1 for _, _, x in runs(d) if x == c) for d in lanes)
        lb += mx if mx > 0 else int(c in remaining and c != cur)
    return lb


def lane_transitions(lanes):
    """Color transitions inside the lanes (pairs of neighbors of different colors), as in src/core/bounds.cpp."""
    return sum(len(runs(d)) - 1 for d in lanes if d)


def car_style(color, ncolors):
    """Fill, hatch and text color of a car of the given color (1..ncolors)."""
    hues = HUES_5 if ncolors <= len(HUES_5) else HUES_8
    face = hues[(color - 1) % len(hues)]
    hatch = HATCHES[min((color - 1) // len(hues), len(HATCHES) - 1)]
    return face, hatch, ("#0b0b0b" if face == YELLOW else "#ffffff")


# The functions below draw in data coordinates where one car takes one unit; use them on axes with an equal aspect
# ratio (ax.set_aspect("equal")) so that cars are square.

def draw_car(ax, x, y, color, ncolors, size=0.84, fontsize=8, label=True):
    """A car centered at (x, y): a rounded square with the number of its color."""
    face, hatch, text = car_style(color, ncolors)
    ax.add_patch(FancyBboxPatch((x - size / 2, y - size / 2), size, size,
                                boxstyle=f"round,pad=0,rounding_size={0.16 * size}",
                                facecolor=face, edgecolor=SURFACE if hatch else "none", hatch=hatch or None,
                                linewidth=0))
    if label:
        ax.text(x, y, str(color), ha="center", va="center_baseline", fontsize=fontsize, color=text,
                fontweight="bold")


def draw_slot(ax, x, y, size=0.84):
    """An empty slot of a lane."""
    ax.add_patch(FancyBboxPatch((x - size / 2, y - size / 2), size, size,
                                boxstyle=f"round,pad=0,rounding_size={0.16 * size}", facecolor=EMPTY,
                                edgecolor="none"))


def draw_cars(ax, x, y, colors, ncolors, **kw):
    """A sequence of cars from left to right, the first one at (x, y)."""
    for k, c in enumerate(colors):
        draw_car(ax, x + k, y, c, ncolors, **kw)


def draw_lane(ax, x, y, capacity, colors, ncolors, size=0.84, **kw):
    """A lane with its back slot at (x, y) and its front slot at (x + capacity - 1, y). `colors`: cars in the lane,
    front first (as in the code)."""
    for k in range(capacity):
        draw_slot(ax, x + k, y, size)
    for k, c in enumerate(colors):
        draw_car(ax, x + capacity - 1 - k, y, c, ncolors, size=size, **kw)


def draw_blocks(ax, x, y, colors, ncolors, height=2.4, gap=0.3, fontsize=6.5, min_label=2):
    """A sequence of cars from left to right (car k spans [x + k, x + k + 1]) drawn as blocks of consecutive cars of
    the same color, separated by a gap: one block per color change. The number of the color is printed in every
    block of at least `min_label` cars."""
    for first, length, c in runs(colors):
        face, hatch, text = car_style(c, ncolors)
        w = length - gap
        ax.add_patch(FancyBboxPatch((x + first + gap / 2, y - height / 2), w, height,
                                    boxstyle=f"round,pad=0,rounding_size={min(0.35, w / 2)}", facecolor=face,
                                    edgecolor=SURFACE if hatch else "none", hatch=hatch or None, linewidth=0))
        if length >= min_label:
            ax.text(x + first + length / 2, y, str(c), ha="center", va="center_baseline", fontsize=fontsize,
                    color=text, fontweight="bold")


def draw_color_key(ax, x, y, ncolors, size=0.84, pitch=1.15, fontsize=8, label="colors"):
    """A key of the colors: `label`, right-aligned before x, then one car per color from (x, y) to the right."""
    ax.text(x - 0.75 * pitch, y, label, ha="right", va="center_baseline", color=INK2, fontsize=fontsize + 0.5)
    for c in range(1, ncolors + 1):
        draw_car(ax, x + (c - 1) * pitch, y, c, ncolors, size=size, fontsize=fontsize)


def plot_timeline(inst, rep, title=None, width=10.0):
    """The solution over time. Columns are operations; rows are, from the top, the car stored by each store, the
    content of every lane (one row per slot, front slot at the bottom of the lane) and the car painted by each
    retrieval. A tick under the painted row marks every color change."""
    T = len(rep.steps)
    states = [rep.initial] + [s.lanes for s in rep.steps]  # state k: after operation k (k = 0: initial)
    has_init = any(rep.initial)
    L = len(inst.capacity)
    gap_rows = 0.7  # space between the bands
    y = 0.0
    y_stored = y
    y += 1 + gap_rows
    lane_top = []
    for i in range(L):
        lane_top.append(y)
        y += inst.capacity[i] + gap_rows
    y_painted = y
    rows = y + 1.6

    # Layout in inches: title, subtitle and key of the colors above the plot.
    left, right, top, bottom = 0.85, 0.2, 1.15, 0.55
    plot_h = rows * min(0.2, 9.0 / rows)
    H = plot_h + top + bottom
    fig = plt.figure(figsize=(width, H))
    ax = fig.add_axes([left / width, bottom / H, (width - left - right) / width, plot_h / H])
    x0 = -1 if has_init else 0  # operation k (1-based) spans [k - 1, k]; the initial state spans [-1, 0]
    cw = 0.32  # horizontal gap between consecutive cars in a row, in operations
    h = 0.8

    def cell(xa, xb, yc, c):
        face, hatch, _ = car_style(c, inst.colors)
        ax.add_patch(Rectangle((xa + cw / 2, yc + (1 - h) / 2), xb - xa - cw, h, facecolor=face,
                               edgecolor=SURFACE if hatch else "none", hatch=hatch or None, linewidth=0))

    for k, s in enumerate(rep.steps, start=1):
        cell(k - 1, k, y_stored if s.op == "S" else y_painted, rep.color[s.car])
        if s.change:
            ax.plot([k - 0.5, k - 0.5], [y_painted + 1.12, y_painted + 1.55], color=INK, lw=0.8,
                    solid_capstyle="butt")
    for i in range(L):
        W = inst.capacity[i]
        for p in range(W):  # slot p from the front; the front slot is the bottom row of the band
            yc = lane_top[i] + (W - 1 - p)
            ax.add_patch(Rectangle((x0, yc + (1 - h) / 2), T - x0, h, facecolor="#f4f4f4", edgecolor="none"))
            start, occupant = None, None
            for k, st in enumerate(states + [[[]] * L]):
                car = st[i][p] if p < len(st[i]) else None
                if car != occupant:
                    if occupant is not None:
                        cell(start - 1, k - 1, yc, rep.color[occupant])
                    start, occupant = k, car

    ticks = [lane_top[i] + inst.capacity[i] / 2 for i in range(L)]
    ax.set_yticks([y_stored + 0.5] + ticks + [y_painted + 0.5],
                  ["stored"] + [f"lane {i}" for i in range(L)] + ["painted"])
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(x0, T)
    ax.set_ylim(rows, -0.2)
    ax.set_xlabel("operation (one store or one retrieval)")
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)

    name = os.path.basename(inst.path)
    fig.text(left / width, 1 - 0.14 / H, title or name, ha="left", va="top", fontsize=10.5, color=INK)
    fig.text(left / width, 1 - 0.42 / H,
             f"{T} operations, {color_changes(rep.output())} color changes (ticks under the painted row); "
             "the front slot of every lane is its bottom row", ha="left", va="top", fontsize=8, color=INK2)
    unit = 0.21  # inches per car in the key
    kw = 4.6 + 1.15 * inst.colors
    key = fig.add_axes([left / width, 1 - 0.95 / H, kw * unit / width, 1.2 * unit / H])
    key.set_axis_off()
    key.set_xlim(-4.0, kw - 4.0)
    key.set_ylim(-0.6, 0.6)
    draw_color_key(key, 0, 0, inst.colors, size=0.82, fontsize=7)
    return fig


def save(fig, path):
    """Saves a figure without a timestamp, so that regenerating it rewrites the same file."""
    fig.savefig(path, metadata={"Date": None} if str(path).endswith(".svg") else None)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description="Draw a solution of a paint shop instance over time.")
    ap.add_argument("instance")
    ap.add_argument("solution", help="solution file written by build/paintshop ... --solution-out")
    ap.add_argument("-o", "--out", default="solution.svg", help="output figure (.svg, .png or .pdf)")
    ap.add_argument("--title", default=None)
    a = ap.parse_args()
    inst = read_instance(a.instance)
    rep = replay(inst, read_solution(a.solution))
    with plt.rc_context(STYLE):
        save(plot_timeline(inst, rep, a.title), a.out)
    print(f"{a.out}: {len(rep.steps)} operations, {color_changes(rep.output())} color changes")


if __name__ == "__main__":
    main()
