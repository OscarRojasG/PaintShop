"""Checks the solution files of scripts/experiments/solutions.sh and builds solutions/optimal/ and solutions/index.csv.

For every method, the cost of each run must equal the reported result (exact/, beam/, epping/), and every solution file
must be accepted by `paintshop verify` with that cost. solutions/optimal/ holds one optimal solution for each 2x2 and
3x3 instance: that of the A* where it improves on its upper bound, otherwise that of the beam search with width 10k
(its cost is then the optimum, proven by the A*).

Usage: python scripts/utils/solutions_index.py [--experiments DIR] [--bin build/paintshop]
Run from the root of the repository (instance paths are relative to it).
"""
import argparse
import csv
import shutil
import subprocess
from pathlib import Path

SETS = "instances/stappert2026/"


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def sol_path(sol, method, instance):
    return sol / method / Path(instance[len(SETS):]).with_suffix(".csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiments", default="experiments")
    ap.add_argument("--bin", default="build/paintshop")
    a = ap.parse_args()
    exp = Path(a.experiments)
    sol = exp / "solutions"

    # Reported costs.
    beam = rows(exp / "beam/beam_quadratic.csv") + rows(exp / "beam/beam_other_sets.csv")
    reported = {}
    for r in beam:
        if r["run_cap"] == "0" and r["beta"] in ("1000", "10000"):
            reported[("lcbs_1k" if r["beta"] == "1000" else "lcbs_10k", r["instance"])] = int(r["cost"])
    for r in rows(exp / "epping/epping_benchmark.csv"):
        reported[("rhdp", r["instance"])] = int(r["cost"])
    exact = rows(exp / "exact/astar_2x2.csv") + rows(exp / "exact/astar_3x3.csv")
    for r in exact:
        if int(r["cost"]) < int(r["ub"]):
            reported[("astar", r["instance"])] = int(r["cost"])

    # Costs of the solution runs.
    runs = {}
    for name, method in (("lcbs_runs.csv", None), ("rhdp_runs.csv", "rhdp")):
        for r in rows(sol / name):
            m = method or ("lcbs_1k" if r["beta"] == "1000" else "lcbs_10k")
            runs[(m, r["instance"])] = int(r["cost"])
    for (m, inst), cost in reported.items():  # the A* solutions come from its reported (timed) run
        if m == "astar":
            runs[(m, inst)] = cost
    missing = sorted(set(reported) - set(runs))
    differ = sorted(k for k in reported if k in runs and runs[k] != reported[k])
    assert not missing, f"{len(missing)} runs missing, e.g. {missing[:3]}"
    assert not differ, f"{len(differ)} costs differ from the reported results, e.g. {differ[:3]}"

    # Optimal solutions.
    index = [(m, inst, cost, m) for (m, inst), cost in sorted(reported.items()) if m != "astar"]
    for r in exact:
        inst, z = r["instance"], int(r["cost"])
        src = "astar" if int(r["cost"]) < int(r["ub"]) else "lcbs_10k"
        assert reported[(src, inst)] == z, (inst, src)
        dst = sol_path(sol, "optimal", inst)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sol_path(sol, src, inst), dst)
        index.append(("optimal", inst, z, src))

    # Independent verification of every file.
    for m, inst, cost, _ in index:
        out = subprocess.run([a.bin, "verify", inst, str(sol_path(sol, m, inst))], capture_output=True, text=True)
        assert f"valid=1 cost={cost}" in out.stdout, (m, inst, out.stdout, out.stderr)

    with open(sol / "index.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["method", "instance", "cost", "source"])
        w.writerows(index)
    counts = {}
    for m, *_ in index:
        counts[m] = counts.get(m, 0) + 1
    print("verified:", counts)


if __name__ == "__main__":
    main()
