"""Shared helpers for the analysis scripts: reading result files and grouping instances.

Result files are CSV files with one row per run: instance, solver, then the columns of the solver
(see `build/paintshop header <solver>`). Empty cells mean "no value" (e.g. no cost when a search hit its limit).
"""
import csv
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import settings  # noqa: E402  (paths: settings.env / settings.local.env)

EXPERIMENTS = str(settings.EXPERIMENTS_DIR)
TABLES = str(settings.TABLES_DIR)

# The 17 groups of the main set (colors, lanes = lane capacity), in the order of the paper.
MAIN_GROUPS = [(5, 2), (5, 3), (5, 4)] + [(10, b) for b in range(2, 9)] + [(15, b) for b in range(2, 9)]

_NAME = re.compile(r"instance_(\d+)_([\dx]+)_(\d+)_(\d+)\.mix$")


def instance_fields(path):
    """Dataset, colors, size (lanes, or lanes x capacity), length and index of an instance path."""
    m = _NAME.search(path)
    parts = path.split("/")
    dataset = parts[2]
    if dataset == "imbalanced_color_distributions":
        dataset += "/" + parts[3]
    return {"instance": path, "dataset": dataset, "colors": int(m[1]), "size": m[2], "length": int(m[3]),
            "index": int(m[4])}


def load(*relpaths, **filters):
    """Rows of the given CSV files (relative to experiments/) whose columns equal the given filters, with the fields
    of the instance (dataset, colors, size, length, index) added."""
    out = []
    for rel in relpaths:
        with open(os.path.join(EXPERIMENTS, rel), newline="") as f:
            for row in csv.DictReader(f):
                row.update(instance_fields(row["instance"]))
                if all(str(row.get(k)) == str(v) for k, v in filters.items()):
                    out.append(row)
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


def seed_mean(records, field="cost", cast=int, key=None):
    """{key(record): mean of field over the records with that key} (default key: instance path), e.g. the mean over the
    seeds of the random tie-break."""
    key = key or (lambda r: r["instance"])
    acc = defaultdict(list)
    for r in records:
        acc[key(r)].append(cast(r[field]))
    return {k: sum(v) / len(v) for k, v in acc.items()}
