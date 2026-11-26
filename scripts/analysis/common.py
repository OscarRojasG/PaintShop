"""Shared helpers for the analysis scripts: parsing result lines and grouping instances.

Result lines (one per run) look like
    instances/stappert2026/quadratic_buffer/instance_10_3_100_4.mix beam beta=1000 guide=fragtr ... cost=41 valid=1
"""
import os
import re
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXPERIMENTS = os.path.join(ROOT, "experiments")
TABLES = os.path.join(EXPERIMENTS, "tables")

# The 17 groups of the main set (colors, lanes = lane capacity), in the order of the paper.
MAIN_GROUPS = [(5, 2), (5, 3), (5, 4)] + [(10, b) for b in range(2, 9)] + [(15, b) for b in range(2, 9)]

_NAME = re.compile(r"instance_(\d+)_([\dx]+)_100_(\d+)\.mix$")


def parse_line(line):
    tok = line.split()
    rec = {"instance": tok[0], "solver": tok[1]}
    for kv in tok[2:]:
        k, v = kv.split("=", 1)
        rec[k] = v
    m = _NAME.search(rec["instance"])
    rec["colors"], rec["size"], rec["index"] = int(m[1]), m[2], int(m[3])
    rec["dataset"] = rec["instance"].split("/")[2]
    if rec["dataset"] == "imbalanced_color_distributions":
        rec["dataset"] += "/" + rec["instance"].split("/")[3]
    return rec


def instance_fields(path):
    """Dataset, colors, size and index of an instance path."""
    return parse_line(path + " -")


def load(*relpaths, **filters):
    """Records of the given files (relative to experiments/) whose fields equal the given filters."""
    out = []
    for rel in relpaths:
        with open(os.path.join(EXPERIMENTS, rel)) as f:
            for line in f:
                if not line.strip():
                    continue
                rec = parse_line(line)
                if all(str(rec.get(k)) == str(v) for k, v in filters.items()):
                    out.append(rec)
    return out


def by_instance(records, field="cost", cast=int):
    """{(colors, size, index): value} for the main set (size as int for square buffers)."""
    out = {}
    for r in records:
        size = int(r["size"]) if r["size"].isdigit() else r["size"]
        out[(r["colors"], size, r["index"])] = cast(r[field])
    return out


def group_mean(values, group):
    """Mean over the 10 instances of a group (colors, size) of a {(colors, size, index): value} dict."""
    v = [x for (c, b, k), x in values.items() if (c, b) == group]
    return sum(v) / len(v)


def label(group):
    c, b = group
    return f"{c}_{b}x{b}" if isinstance(b, int) else f"{c}_{b}"


def write_table(name, text):
    os.makedirs(TABLES, exist_ok=True)
    with open(os.path.join(TABLES, name), "w") as f:
        f.write(text if text.endswith("\n") else text + "\n")
    print(text)


class Report:
    """Collects printed lines and writes them to experiments/tables/<name>."""

    def __init__(self, name):
        self.name, self.lines = name, []

    def __call__(self, line=""):
        self.lines.append(line)

    def save(self):
        write_table(self.name, "\n".join(self.lines))


def nested():
    return defaultdict(dict)
