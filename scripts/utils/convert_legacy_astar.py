"""Converts the result lines of the exact A* runs on 3x3 instances made with the pilot code (one `key=value` line per
run, Spanish keys) into rows of the current CSV format. These runs need more than 100 GB of memory and were made on a
large-memory machine; the pilot A* is the same algorithm as `astar --decoder full` (it reproduces the optimum and the
number of expanded states exactly on the instances that were rerun). Values are copied unchanged; the upper bound used
was not recorded, so the `ub` column is empty.

Usage: python scripts/utils/convert_legacy_astar.py <legacy.txt> [...] > rows.csv   (rows only, no header)
"""
import sys

PREFIXES = {"inst/": "instances/stappert2026/quadratic_buffer/",  # main set
            "inst2/": "instances/stappert2026/"}                   # other sets
COLUMNS = ["decoder", "ub", "cost", "optimal", "ub_proven", "lower_bound", "states", "time"]
KEYS = {"opt": "optimal", "estados": "states", "t": "time", "cota_inf": "lower_bound"}


def convert(line):
    line = line.replace("\0", "").replace("(UB demostrado óptimo)", "ub_proven=1")
    tok = line.split()
    path = tok[0]
    for old, new in PREFIXES.items():
        if path.startswith(old):
            path = new + path[len(old):]
            break
    else:
        raise ValueError(f"unexpected path {path}")
    assert tok[1] == "astar"
    values = {"decoder": "full"}
    for kv in tok[2:]:
        k, v = kv.split("=", 1)
        values[KEYS.get(k, k)] = v
    if values.get("optimal") == "1":
        values.setdefault("ub_proven", "0")
    return ",".join([path, "astar"] + [values.get(c, "") for c in COLUMNS])


if __name__ == "__main__":
    for name in sys.argv[1:]:
        for line in open(name, encoding="utf-8"):
            if line.replace("\0", "").strip() and "FALLO" not in line:
                print(convert(line))
