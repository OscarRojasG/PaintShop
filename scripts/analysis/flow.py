"""Flow continuity (secondary metric of Stappert et al., Sec. 6.6): longest exclusive run of stores or retrievals in
the beam search solutions, and the cost of capping it.

Outputs: experiments/tables/flow_max_run.txt, experiments/tables/flow_run_cap.txt
"""
import statistics as st
from collections import Counter, defaultdict

from common import Report, load

DATASETS = ("initially_filled_buffer", "quadratic_buffer")


def max_run_table():
    D = defaultdict(list)
    for r in load("flow/beam_lbtr_b1000.txt"):
        assert r["valid"] == "1"
        D[(r["dataset"], int(r["size"]))].append(int(r["max_run"]))
    out = Report("flow_max_run.txt")
    out("Longest exclusive run of stores or retrievals (beam beta=1000), by buffer size:")
    for ds in DATASETS:
        out(ds)
        for b in range(2, 9):
            v = D[(ds, b)]
            if v:
                out(f"  {b}x{b} (cap {b * b:2d}): mean {st.mean(v):5.1f}  median {st.median(v):4.1f}  "
                    f"max {max(v):3d}  (n={len(v)})")
    out.save()


def run_cap_table():
    D, X, fail = defaultdict(dict), defaultdict(dict), Counter()
    for r in load("flow/beam_lbtr_b1000_run_cap.txt"):
        K = int(r["run_cap"])
        if r["valid"] != "1":
            fail[(r["dataset"], K)] += 1
            continue
        D[(r["dataset"], r["colors"], int(r["size"]), K)][r["index"]] = int(r["cost"])
        X[(r["dataset"], int(r["size"]), K)][(r["colors"], r["index"])] = int(r["max_run"])
    out = Report("flow_run_cap.txt")
    out(f"Failures (no feasible solution with the cap): {dict(fail)}")
    for ds in ("quadratic_buffer", "initially_filled_buffer"):
        out()
        out(f"== {ds}: mean color changes (beta=1000) by cap K on the exclusive run ==")
        out("group     K=inf    K=20    K=10     K=5   | mean longest run with K=inf")
        for C in (5, 10, 15):
            for B in range(2, 9):
                row = []
                for K in (0, 20, 10, 5):
                    v = D.get((ds, C, B, K), {})
                    row.append(f"{st.mean(v.values()):6.1f}" if len(v) >= 10 else "   -  ")
                if any(x.strip() != "-" for x in row):
                    mx = [x for (c, k), x in X.get((ds, B, 0), {}).items() if c == C]
                    out(f"{C}_{B}x{B}   " + "  ".join(row) + f"   | {st.mean(mx) if mx else float('nan'):5.1f}")
    out.save()


if __name__ == "__main__":
    max_run_table()
    run_cap_table()
