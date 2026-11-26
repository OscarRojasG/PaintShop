#pragma once

#include <string>

#include "core/state.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Beam search over the full operation space (store in any lane / retrieve from any lane), with the forced greedy
// retrievals applied after every decision, duplicate detection over each level, and symmetry between identical lanes.
// Nodes are ranked by f = cost + h + (tie-breaker), where the guide selects h:
//   fragtr : fragmentation bound + 1e-3 * transitions inside the lanes (proposed method)
//   frag   : fragmentation bound
//   lbtr   : distinct remaining colors + 1e-3 * transitions
//   lb     : distinct remaining colors
//   none   : cost only (criterion of Epping's rolling-horizon DP; used for the ablation)
// Optionally, a cap K on the length of exclusive store/retrieve runs (flow continuity, Stappert et al. Sec. 6.6).
struct BeamSearchParams {
    int beta = 1000;
    std::string guide = "fragtr";
    int run_cap = 0;                  // 0 = unlimited
    std::string assignment_out = "";  // if set, writes the lane of each stored car of the best solution
};

class BeamSearchSolver : public Solver {
public:
    explicit BeamSearchSolver(BeamSearchParams p) : p_(std::move(p)) {}
    std::string name() const override { return "beam"; }
    Result solve(const Instance& I) override;
    // Runs the search and returns the best complete state (cost in State::cost; INT_MAX cost if none was found).
    State search(const Instance& I);

private:
    BeamSearchParams p_;
};

}  // namespace paintshop
