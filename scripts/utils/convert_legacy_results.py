"""One-off conversion of the result files of the pilot implementation (Spanish keys, single runs/ folder) into the
layout of experiments/. Only keys, solver names and instance paths are renamed; values are copied unchanged.

Usage: python scripts/utils/convert_legacy_results.py <old_runs_dir> <experiments_dir>
"""
import os
import re
import sys

KEYS = {
    "valida": "valid", "t": "time", "h": "guide", "cap": "run_cap", "maxexcl": "max_run",
    "Fu": "fu", "Fl": "fl", "valida2": "valid_greedy", "greedyfill": "greedy_fill", "valida3": "valid_fill",
    "w": "window", "M": "max_states", "ventanas": "windows", "truncadas": "truncated", "expandidos": "expanded",
    "estados": "states", "opt": "optimal",
    "T": "time_limit", "Bs": "decoder_width", "Bf": "final_width", "T0": "t0", "Tf": "tf",
    "greedy0": "greedy_start", "best_busqueda": "best_search", "iter": "iterations", "acept": "accepted",
}
SOLVERS = {"paper": "greedy-paper", "greedyfill": "greedy-fill", "beam": "beam", "exact": "exact",
           "astar": "astar", "sa": "sa", "epping": "epping", "eppingf": "epping"}


def convert_path(p):
    if p.startswith("data/"):
        return "instances/stappert2026/" + p[len("data/"):]
    if p.startswith("inst/"):  # A* runs on the server (main set, 3x3)
        return "instances/stappert2026/quadratic_buffer/" + p[len("inst/"):]
    if p.startswith("inst2/"):  # A* runs on the server (other sets, 3x3)
        return "instances/stappert2026/" + p[len("inst2/"):]
    raise ValueError(p)


def convert_line(line):
    line = line.replace("(UB demostrado óptimo)", "ub_proven=1")
    tok = line.split()
    path, solver, rest = convert_path(tok[0]), tok[1], tok[2:]
    out = [path, SOLVERS[solver]]
    if solver in ("epping", "eppingf"):
        out.append("select=" + ("bound" if solver == "eppingf" else "cost"))
    if rest == ["SIN_RESOLVER"]:  # exact search killed by the time or memory limit
        return " ".join(out + ["status=unsolved"])
    for kv in rest:
        k, v = kv.split("=", 1)
        out.append(f"{KEYS.get(k, k)}={v}")
    return " ".join(out)


def convert_restricted(line, decoder):
    # "<path> <beam 10k cost> <best cost reachable with the decoder>"
    path, ub, cost = line.split()
    return f"{convert_path(path)} astar decoder={decoder} beam_cost={ub} cost={cost}"


# (source file, destination, optional line filter)
PLAN = [
    ("quad.txt", "greedy/greedy_fill_quadratic.txt", lambda l: " greedyfill " in l),
    ("paper_greedy.txt", "greedy/greedy_paper_quadratic.txt", None),
    ("other.txt", "greedy/greedy_paper_other_sets.txt", lambda l: " paper " in l),
    ("quad.txt", "beam_lbtr/beam_lbtr_quadratic.txt", lambda l: " beam " in l),
    ("quad_frag.txt", "beam_fragtr/beam_fragtr_quadratic.txt", None),
    ("other.txt", "beam_fragtr/beam_fragtr_other_sets.txt", lambda l: " beam " in l),
    ("flow_b1000.txt", "flow/beam_lbtr_b1000.txt", None),
    ("cap_b1000.txt", "flow/beam_lbtr_b1000_run_cap.txt", None),
    ("exact2.txt", "exact/exact_2x2.txt", None),
    ("exact23.txt", "exact/exact_2x2_rerun.txt", None),
    ("exact3.txt", "exact/exact_3x3_attempt.txt", None),
    ("astar3_server.txt", "exact/astar_3x3_quadratic.txt", None),
    # 50 of 90 runs; the other 40 lines were lost (concurrent appends from two nodes to one shared file).
    ("astar3_other_server.txt", "exact/astar_3x3_other_sets.txt", None),
    ("epping.txt", "epping/epping_quadratic.txt", None),
    ("abl_none.txt", "ablation/beam_none_quadratic.txt", None),
    ("sa_tune.txt", "sa/sa_tuning_round1.txt", None),
    ("sa_tune2.txt", "sa/sa_tuning_round2.txt", None),
    ("sa60.txt", "sa/sa_60s.txt", None),
    ("sa_eq.txt", "sa/sa_time_matched.txt", None),
    ("hyb_tune.txt", "hybrid/hybrid_tuning.txt", None),
    ("hyb60.txt", "hybrid/hybrid_60s.txt", None),
]
RESTRICTED = [("restr2.txt", "A"), ("restr2B.txt", "B"), ("restr2C.txt", "C")]


def main(old, new):
    for src, dst, keep in PLAN:
        lines = [l.rstrip("\n") for l in open(os.path.join(old, src)) if l.strip()]
        lines = [convert_line(l) for l in lines if keep is None or keep(l)]
        os.makedirs(os.path.dirname(os.path.join(new, dst)), exist_ok=True)
        with open(os.path.join(new, dst), "w") as f:
            f.write("\n".join(lines) + "\n")
        print(f"{src:20s} -> {dst:45s} {len(lines)} lines")
    for src, dec in RESTRICTED:
        dst = f"decoder_completeness/astar_decoder_{dec}_2x2.txt"
        lines = [convert_restricted(l, dec) for l in open(os.path.join(old, src)) if l.strip()]
        os.makedirs(os.path.join(new, "decoder_completeness"), exist_ok=True)
        with open(os.path.join(new, dst), "w") as f:
            f.write("\n".join(lines) + "\n")
        print(f"{src:20s} -> {dst:45s} {len(lines)} lines")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
