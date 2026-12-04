"""Invariance test: the solvers that use full lane symmetry must give the same cost on copies of an instance whose
lanes are renumbered (capacities and initial contents permuted together). Physically these copies are the same
problem.

Checks Epping (--symmetry full) and the beam search (--symmetry full, fixed tie-break seed) on instances of the four
benchmark sets, plus copies with unequal lane capacities (not present in the benchmark) to exercise the capacity
part of the canonical order. Epping with --symmetry local is run as a control: it is not invariant, so the test
reports how many of its instances change (it does not fail on them).

Usage (from the repository root, after building):  python tests/invariance.py [--jobs N] [--perms K] [--per-set N]
Takes about 15 minutes with 8 processes.
"""
import argparse
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import settings  # noqa: E402

BIN = os.path.join(ROOT, "build", "paintshop")
DATA = str(settings.DATA_DIR)
SETS = ["quadratic_buffer", "rectangular_buffer", "imbalanced_color_distributions", "initially_filled_buffer"]
SOLVERS = {
    "epping-full": ["epping", "--select", "bound", "--window", "6", "--max-states", "50000", "--symmetry", "full"],
    "epping-local": ["epping", "--select", "bound", "--window", "6", "--max-states", "50000", "--symmetry", "local"],
    "beam-full": ["beam", "--beta", "100", "--symmetry", "full", "--tie-break", "random:1"],
}


def instances(rng, per_set):
    out = []
    for s in SETS:
        base = os.path.join(DATA, "instances", "stappert2026", s)
        files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(base) for f in fs if f.endswith(".mix"))
        out += rng.sample(files, per_set)
    return out


def read_rows(path):
    with open(path) as f:
        return [l.split() for l in f.read().split("\n") if l.strip()]


def write(rows, W, init, path):
    with open(path, "w") as f:
        f.write(" ".join(rows[0]) + "\n" + " ".join(map(str, W)) + "\n" + " ".join(rows[2]) + "\n")
        for lane in init:
            f.write((" ".join(lane) if lane else "0") + "\n")


def variants(path, rng, k, tmp, unequal):
    """The instance (possibly with unequal capacities) and k copies with the lanes permuted at random."""
    rows = read_rows(path)
    W = [int(x) for x in rows[1]]
    L = len(W)
    init = [[x for x in (rows[3 + i] if 3 + i < len(rows) else []) if x != "0"] for i in range(L)]
    if unequal:  # capacity + (i mod 3), so that lanes of every class remain feasible for the initial contents
        W = [w + i % 3 for i, w in enumerate(W)]
    name = os.path.relpath(path, DATA)[:-4].replace("/", "__") + ("_uneq" if unequal else "")
    out = []
    for j in range(k + 1):
        p = list(range(L))
        if j > 0:
            while p == list(range(L)) and L > 1:
                rng.shuffle(p)
        f = os.path.join(tmp, f"{name}_p{j}.mix")
        write(rows, [W[i] for i in p], [init[i] for i in p], f)
        out.append(f)
    return out


def cost(args, f):
    r = subprocess.run([BIN, args[0], f] + args[1:], capture_output=True, text=True, check=True)
    line = r.stdout.strip().splitlines()[-1].split(",")
    c = {"epping": 5, "beam": 7}[args[0]]  # cost column; the next one is the validity flag
    assert line[c + 1] == "1", f"invalid solution: {f}"
    return int(line[c])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=os.cpu_count())
    ap.add_argument("--perms", type=int, default=3)
    ap.add_argument("--per-set", type=int, default=4)
    a = ap.parse_args()
    rng = random.Random(12345)
    with tempfile.TemporaryDirectory() as tmp:
        groups = []
        for f in instances(rng, a.per_set):
            for unequal in (False, True):
                groups.append(variants(f, rng, a.perms, tmp, unequal))
        tasks = [(s, f) for s in SOLVERS for g in groups for f in g]
        with ThreadPoolExecutor(a.jobs) as ex:
            res = dict(zip(tasks, ex.map(lambda t: cost(SOLVERS[t[0]], t[1]), tasks)))
    failed = False
    for s in SOLVERS:
        changed = [g for g in groups if len({res[(s, f)] for f in g}) > 1]
        print(f"{s}: {len(changed)}/{len(groups)} instances change under lane renumbering")
        for g in changed[:5]:
            print("   ", os.path.basename(g[0]), [res[(s, f)] for f in g])
        if s.endswith("full") and changed:
            failed = True
    print("FAIL" if failed else "OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
