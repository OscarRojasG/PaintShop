#pragma once

#include <string>
#include <vector>

#include "core/state.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Beam search over the full operation space (store in any lane / retrieve from any lane), with the forced greedy
// retrievals applied after every decision, duplicate detection over each level, and full lane symmetry: states that
// differ only by a permutation of lanes of equal capacity are merged (canonical key, as in Epping 2004, Sec. 7.2.2).
// Nodes are ranked by f = cost + h + w * (color changes within the lanes), then by the tie-break. The guide selects h:
//   frag : fragmentation bound (proposed method)
//   lb   : distinct remaining colors
//   none : h = 0 (with w = 0, the cost-only criterion of Epping's original DP; used for the ablation)
// Since costs and bounds are integers, a w below 1 / (maximum within-lane changes) only breaks ties between equal cost + h.
// Optionally, a cap K on the length of exclusive store/retrieve runs (flow continuity, Stappert et al. Sec. 6.6).
// The defaults are the configuration selected on the validation set (scripts/paper/calibration.py).
struct BeamSearchParams {
    int beta = 1000;
    std::string guide = "frag";
    double tr_weight = 0.4;  // weight w of the within-lane color changes
    // Maximum length of an exclusive run of stores or retrievals (0 = unlimited). States that can no longer be
    // completed within the cap are pruned with an exact test (Simulator::viable), so the search never fails.
    int run_cap = 0;
    // Tie-break after the score: progress, key, generation, fill, cost-high or random:<seed> (see the comparator in
    // beam_search.cpp).
    std::string tie_break = "fill";
    std::string solution_out = "";  // if set, writes the best solution (see core/solution.hpp)
};

class BeamSearchSolver : public Solver {
public:
    explicit BeamSearchSolver(BeamSearchParams p) : p_(std::move(p)) {}
    std::string name() const override { return "beam"; }
    std::vector<std::string> columns() const override {
        return {"beta", "guide", "tr_weight", "run_cap", "tie_break", "cost", "valid", "time", "max_run"};
    }
    Result solve(const Instance& I) override;

private:
    // Runs the search: returns the cost of the best solution and writes its decisions (stores and non-forced
    // retrievals, in order; the forced greedy retrievals are applied after each one).
    int search(const Instance& I, std::vector<Move>& decisions);

    BeamSearchParams p_;
};

}  // namespace paintshop
