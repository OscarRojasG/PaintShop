"""Regression test: reruns a fast subset of the reported experiments with the current binary and checks that the
deterministic solvers reproduce the stored results exactly (cost and method-specific statistics).

Usage (from the repository root, after building):  python tests/regression.py [--jobs N]
Takes about two minutes with 8 processes.
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "analysis"))
from common import MAIN_GROUPS, load, parse_line  # noqa: E402

BIN = os.path.join(ROOT, "build", "paintshop")
MAIN = "instances/stappert2026/quadratic_buffer"


def first_of_each_group():
    return [f"{MAIN}/instance_{c}_{b}_100_0.mix" for c, b in MAIN_GROUPS]


def cases():
    """(command arguments, reference file, filters identifying the reference line, fields to compare)."""
    out = []
    for f in sorted(os.listdir(os.path.join(ROOT, MAIN))):
        if "_2_100_" in f:
            out.append((["exact", f"{MAIN}/{f}"], "exact/exact_2x2.txt", {}, ["cost", "states"]))
    for inst in first_of_each_group():
        out.append((["beam", inst, "--beta", "1000", "--guide", "fragtr"], "beam_fragtr/beam_fragtr_quadratic.txt",
                    {"beta": "1000"}, ["cost", "valid", "max_run"]))
        out.append((["greedy-paper", inst], "greedy/greedy_paper_quadratic.txt", {},
                    ["greedy", "valid_greedy", "greedy_fill", "fl", "fu", "valid_fill"]))
        out.append((["epping", inst, "--select", "bound", "--window", "4", "--max-states", "50000"],
                    "epping/epping_quadratic.txt", {"select": "bound", "window": "4"},
                    ["cost", "valid", "windows", "truncated", "expanded"]))
    for k in range(5):
        inst = f"{MAIN}/instance_10_2_100_{k}.mix"
        ref = [r for r in load("decoder_completeness/astar_decoder_B_2x2.txt") if r["instance"] == inst][0]
        out.append((["astar", inst, "--ub", str(int(ref["beam_cost"]) + 40), "--max-states-millions", "50",
                     "--decoder", "B"], "decoder_completeness/astar_decoder_B_2x2.txt", {}, ["cost"]))
    return out


def run(args):
    res = subprocess.run([BIN] + args, cwd=ROOT, capture_output=True, text=True, check=True)
    return parse_line(res.stdout.strip())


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

    # The simulated annealing with an iteration budget instead of the clock must be reproducible.
    sa = ["sa", f"{MAIN}/instance_15_5_100_1.mix", "--time-limit", "5", "--max-iterations", "2000", "--seed", "3"]
    r1, r2 = run(sa), run(sa)
    keys = ["greedy_start", "best_search", "cost", "valid", "iterations", "accepted"]
    if any(r1[k] != r2[k] for k in keys) or r1["valid"] != "1":
        failures += 1
        print("FAIL sa reproducibility", {k: (r1[k], r2[k]) for k in keys})

    # The LNS with an iteration budget must be reproducible and start from the beam search (width 1k) solution.
    inst = f"{MAIN}/instance_15_5_100_1.mix"
    lns = ["lns", inst, "--max-iterations", "100", "--seed", "3"]
    r1, r2 = run(lns), run(lns)
    keys = ["beam_cost", "cost", "valid", "accepted", "improvements", "failed"]
    ref = [r for r in load("beam_fragtr/beam_fragtr_quadratic.txt", beta="1000") if r["instance"] == inst][0]
    if (any(r1[k] != r2[k] for k in keys) or r1["valid"] != "1" or r1["beam_cost"] != ref["cost"]
            or int(r1["cost"]) > int(r1["beam_cost"])):
        failures += 1
        print("FAIL lns reproducibility", {k: (r1[k], r2[k]) for k in keys}, "beam 1k:", ref["cost"])

    print(f"{len(tests) + 2} checks, {failures} failures")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
