"""Flow continuity (secondary metric of Stappert et al., Sec. 6.6): longest exclusive run of stores or retrievals in
the solutions of the selected beam search, and the cost of capping it (exact feasibility pruning, flow.sh). Means over
the 5 seeds of the random tie-break.

Outputs: experiments/tables/flow_max_run.txt, experiments/tables/flow_run_cap.txt
"""
import statistics as st
from collections import defaultdict

from common import MAIN_GROUPS, Report, label, load

DATASETS = ("quadratic_buffer", "initially_filled_buffer")
CAPS = (0, 20, 10, 5)


def main():
    rows = load("flow/beam_run_cap.csv")
    assert all(r["valid"] == "1" for r in rows), "invalid solutions"
    cost, run = defaultdict(list), defaultdict(list)  # (dataset, beta, K, group) -> values over instances and seeds
    for r in rows:
        k = (r["dataset"], int(r["beta"]), int(r["run_cap"]), (r["colors"], int(r["size"])))
        cost[k].append(int(r["cost"]))
        run[k].append(int(r["max_run"]))
        assert int(r["run_cap"]) == 0 or int(r["max_run"]) <= int(r["run_cap"]), r["instance"]

    out = Report("flow_max_run.txt")
    out("Longest exclusive run of stores or retrievals without a cap (mean over instances and seeds), by group:")
    for ds in DATASETS:
        out()
        out(f"== {ds} ==   group (capacity): width 1k / width 10k")
        for g in MAIN_GROUPS:
            out(f"  {label(g):8s} ({g[1] * g[1]:2d}): " + " / ".join(f"{st.mean(run[(ds, b, 0, g)]):5.1f}"
                                                                    for b in (1000, 10000)))
    out.save()

    out = Report("flow_run_cap.txt")
    out("Mean color changes by cap K on the exclusive run (K = inf: no cap); sums of the group means.")
    for ds in DATASETS:
        for b in (1000, 10000):
            out()
            out(f"== {ds}, width {b // 1000}k ==")
            out("group      " + "".join(f"{'K=' + (str(K) if K else 'inf'):>9s}" for K in CAPS))
            tot = defaultdict(float)
            for g in MAIN_GROUPS:
                v = [st.mean(cost[(ds, b, K, g)]) for K in CAPS]
                for K, x in zip(CAPS, v):
                    tot[K] += x
                out(f"{label(g):10s} " + "".join(f"{x:9.1f}" for x in v))
            out("SUM        " + "".join(f"{tot[K]:9.1f}" for K in CAPS))
            out("vs K=inf   " + "".join(f"{100 * (tot[K] / tot[0] - 1):+8.1f}%" for K in CAPS))
    out.save()


if __name__ == "__main__":
    main()
