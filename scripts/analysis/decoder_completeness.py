"""Completeness of lane-assignment decoders: best cost reachable with each restricted move set (A*), against the
optimum, on the 30 instances of 2x2 (where the beam search with width 10k is optimal on all of them).

Output: experiments/tables/decoder_completeness.txt
"""
from collections import Counter

from common import Report, load

DESCRIPTION = {
    "A": "store in the chosen lane; retrieve its front first only if it is full",
    "B": "A + retrieve j >= 0 fronts of the chosen lane before storing",
    "C": "A + j >= 0 early retrievals, each from the lane with the longest front block",
}


def main():
    opt = {r["instance"]: int(r["cost"]) for r in load("exact/exact_2x2.txt")}
    out = Report("decoder_completeness.txt")
    out("decoder  optimal/30  excess over the optimum (+1/+2/+3...)  description")
    for dec in "ABC":
        recs = load(f"decoder_completeness/astar_decoder_{dec}_2x2.txt")
        # Legacy lines also store the beam cost used to set the bound (equal to the optimum on 2x2).
        assert all(int(r["beam_cost"]) == opt[r["instance"]] for r in recs if "beam_cost" in r)
        diff = Counter(int(r["cost"]) - opt[r["instance"]] for r in recs)
        excess = " / ".join(f"+{d}:{diff[d]}" for d in sorted(diff) if d > 0)
        out(f"{dec:7s}  {diff[0]:2d}/{len(recs)}       {excess:38s} {DESCRIPTION[dec]}")
    out.save()


if __name__ == "__main__":
    main()
