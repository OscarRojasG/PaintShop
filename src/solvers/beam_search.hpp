#pragma once

#include <string>
#include <vector>

#include "core/state.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Beam search over the full operation space (store in any lane / retrieve from any lane), with the forced greedy
// retrievals applied after every decision, duplicate detection over each level, and symmetry between identical lanes.
// Nodes are ranked by f = cost + h + w * (transitions inside the lanes), then by the tie-break. The guide selects h:
//   fragtr : fragmentation bound, w = 1e-3 by default (proposed method)
//   frag   : fragmentation bound, w = 0 by default
//   lbtr   : distinct remaining colors, w = 1e-3 by default
//   lb     : distinct remaining colors, w = 0 by default
//   none   : no bound, w = 0 by default (cost only: criterion of Epping's rolling-horizon DP; used for the ablation)
// --tr-weight sets w for any guide. Since costs and bounds are integers, a w below 1 / (maximum transitions) only
// breaks ties between equal cost + h.
// Optionally, a cap K on the length of exclusive store/retrieve runs (flow continuity, Stappert et al. Sec. 6.6).
struct BeamSearchParams {
    int beta = 1000;
    std::string guide = "fragtr";
    double tr_weight = -1;            // weight w of the transitions; < 0 = default of the guide (see above)
    int run_cap = 0;                  // 0 = unlimited
    // With a run cap: weight of the penalty on the occupancy that could not drop to the cap before the input runs out.
    double cap_penalty = 0.5;
    // Tie-break after the score: progress, key, generation, fill, cost-low, cost-high or random:<seed> (see the
    // comparator in beam_search.cpp); selected on the validation set (scripts/analysis/selection.py).
    std::string tie_break = "progress";
    std::string assignment_out = "";  // if set, writes the lane of each stored car of the best solution
    std::string solution_out = "";    // if set, writes the best solution (see core/solution.hpp)
    std::string stats_out = "";       // if set, writes per-level diagnostics (ties at the cut, diversity)
};

class BeamSearchSolver : public Solver {
public:
    explicit BeamSearchSolver(BeamSearchParams p) : p_(std::move(p)) {}
    std::string name() const override { return "beam"; }
    std::vector<std::string> columns() const override {
        return {"beta", "guide", "tr_weight", "run_cap", "cap_penalty", "tie_break", "cost", "valid", "time",
                "max_run"};
    }
    Result solve(const Instance& I) override;
    // Runs the search: returns the cost of the best solution and writes its decisions (stores and non-forced
    // retrievals, in order; the forced greedy retrievals are applied after each one). Used by the LNS.
    int search(const Instance& I, std::vector<Move>& decisions);

private:
    BeamSearchParams p_;
};

}  // namespace paintshop
