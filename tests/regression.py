"""Regression test: reruns a fast subset of the reported experiments with the current binary and checks that the
deterministic solvers reproduce the stored results exactly (cost and method-specific statistics).

Usage (from the repository root, after building):  python tests/regression.py [--jobs N]
Takes about two minutes with 8 processes.
"""
import argparse
import csv
import io
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import settings  # noqa: E402

BIN = os.path.join(ROOT, "build", "paintshop")
DATA = str(settings.DATA_DIR)  # instance paths are relative to DATA_DIR
MAIN = "instances/stappert2026/quadratic_buffer"
# The 17 groups of the main set (colors, lanes = lane capacity).
MAIN_GROUPS = [(5, 2), (5, 3), (5, 4)] + [(10, b) for b in range(2, 9)] + [(15, b) for b in range(2, 9)]


def load(rel, **filters):
    """Rows of a result file (relative to the experiments directory) whose columns equal the given filters."""
    with open(os.path.join(settings.EXPERIMENTS_DIR, rel), newline="") as f:
        return [r for r in csv.DictReader(f) if all(r.get(k) == str(v) for k, v in filters.items())]


def first_of_each_group():
    return [f"{MAIN}/instance_{c}_{b}_100_0.mix" for c, b in MAIN_GROUPS]


def cases():
    """(command arguments, reference file, filters identifying the reference line, fields to compare)."""
    out = []
    astar = {r["instance"]: r for r in load("exact/astar_2x2.csv")}
    for f in sorted(os.listdir(os.path.join(DATA, MAIN))):
        if "_2_100_" in f:
            inst = f"{MAIN}/{f}"
            out.append((["astar", inst, "--ub", astar[inst]["ub"], "--max-states-millions", "100000"],
                        "exact/astar_2x2.csv", {}, ["cost", "optimal", "states"]))
    for inst in first_of_each_group():
        out.append((["beam", inst, "--beta", "1000", "--guide", "frag", "--tr-weight", "0.4", "--tie-break", "fill"],
                    "beam/beam_quadratic.csv", {"beta": "1000"}, ["cost", "valid", "max_run"]))
        out.append((["beam", inst, "--beta", "1000", "--guide", "frag", "--tr-weight", "0.4", "--tie-break", "fill",
                     "--run-cap", "10"],
                    "flow/beam_run_cap.csv", {"beta": "1000", "run_cap": "10"}, ["cost", "valid", "max_run"]))
        out.append((["greedy-paper", inst], "greedy/greedy_paper_quadratic.csv", {},
                    ["greedy", "valid_greedy", "greedy_fill", "fl", "fu", "valid_fill"]))
        out.append((["epping", inst, "--select", "bound", "--window", "6", "--max-states", "50000"],
                    "epping/epping_benchmark.csv", {}, ["cost", "valid", "windows", "truncated", "expanded"]))
    return out


def run(args):
    header = subprocess.run([BIN, "header", args[0]], cwd=DATA, capture_output=True, text=True, check=True).stdout
    row = subprocess.run([BIN] + args, cwd=DATA, capture_output=True, text=True, check=True).stdout
    return next(csv.DictReader(io.StringIO(header + row)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    a = ap.parse_args()
    if not os.path.exists(BIN):
        sys.exit(f"binary not found: {BIN} (build first)")

    tests = cases()
    with ThreadPoolExecutor(a.jobs) as ex:
        results = list(ex.map(lambda t: run(t[0]), tests))
    failures = 0
    for (args, rel, flt, fields), got in zip(tests, results):
        refs = [r for r in load(rel, **flt) if r["instance"] == args[1]]
        ref = refs[0]
        bad = {k: (ref[k], got.get(k)) for k in fields if ref[k] != got.get(k)}
        if bad:
            failures += 1
            print("FAIL", " ".join(args), bad)

    print(f"{len(tests)} checks, {failures} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
