#pragma once

#include <string>
#include <vector>

#include "solvers/beam_search.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Large neighborhood search with a beam search as repair operator.
//
// A solution is the list of decisions of the beam search (store the next car in lane i / retrieve the front of lane
// i); the forced greedy retrievals are applied after each decision. The search starts from the beam search solution
// (BeamSearchParams `start`). Each iteration:
//   1. destroy: picks a window of consecutive decisions [i, j), of random length in [window_min, window_max];
//   2. repair: a beam search (width repair_width) from the state before decision i keeps the paths that reach the
//      state before decision j with the same car in every position of every lane (car identities are tracked, so the
//      decisions after j stay feasible and keep their cost). A window that reaches the end of the solution is
//      rebuilt freely (any complete state);
//   3. the cheapest repair replaces the window if it is not worse (equal-cost repairs are accepted: plateau moves).
// Repair guide: cost + h + w * transitions inside the lanes, with h = colors other than the current one that still
// have to leave before the target ("target"), or the fragmentation bound ("frag", and always for a window that
// reaches the end); w is repair_tr_weight, by default the transition weight of the start.
// Duplicate states keep the cheapest one; ties are broken by a seeded hash of the state key, then by the key.
// The time limit (CPU time) covers the whole run, including the initial beam search.
struct LnsParams {
    BeamSearchParams start;   // initial beam search (width, guide, transition weight, tie-break)
    int repair_width = 100;   // width of the repair beam search
    int window_min = 20;      // window length in decisions
    int window_max = 60;
    std::string repair_guide = "target";  // target | frag
    double repair_tr_weight = -1;         // transition weight in the repair guide; < 0 = that of the start
    // Ablations: "colors" drops the tracking of car identities in the repair (it only requires the same colors in
    // every lane position at the target); "improving" accepts only repairs that lower the cost (no plateau moves).
    std::string repair_target = "cars";   // cars | colors
    std::string accept = "equal";         // equal (not worse) | improving
    double time_limit = 60;   // CPU seconds, including the initial beam search
    // If > 0, stop after this many iterations instead of the clock (reproducible runs, used by the regression test).
    long long max_iterations = 0;
    int seed = 1;
    std::string solution_out = "";  // if set, writes the solution (see core/solution.hpp)
};

class LnsSolver : public Solver {
public:
    explicit LnsSolver(LnsParams p) : p_(std::move(p)) {}
    std::string name() const override { return "lns"; }
    std::vector<std::string> columns() const override {
        return {"beta", "guide", "tr_weight", "tie_break", "repair_width", "window",
                "repair_guide", "repair_tr_weight", "repair_target", "accept", "time_limit", "seed",
                "beam_cost", "cost", "valid", "iterations", "accepted", "improvements",
                "failed", "time_beam", "time"};
    }
    Result solve(const Instance& I) override;

private:
    LnsParams p_;
};

}  // namespace paintshop
