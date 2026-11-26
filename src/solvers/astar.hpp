#pragma once

#include <string>

#include "solvers/solver.hpp"

namespace paintshop {

// Exact A* with the fragmentation bound (admissible), forced greedy retrievals, symmetry between identical lanes
// (lanes must have equal capacity) and pruning of every state with f >= ub, where ub is the cost of a known solution
// (e.g. from the beam search). If the search is exhausted without finding a cheaper solution, ub is optimal.
//
// `decoder` restricts the moves to measure what a lane-assignment encoding can reach (decoder completeness):
//   full : unrestricted (exact optimum of the problem)
//   A    : store in the chosen lane; if it is full, first retrieve its front
//   B    : before storing in the chosen lane, retrieve j >= 0 of its fronts (j >= 1 if it is full)
//   C    : before storing, j >= 0 early retrievals, each from the lane with the longest front block
//          (ties: fuller lane, lowest index); if the chosen lane is still full, retrieve its front
// In A, B and C, free (non-greedy) retrievals are allowed only once the input is exhausted.
struct AStarParams {
    int ub = 0;
    long long max_states_millions = 200;
    std::string decoder = "full";
};

class AStarSolver : public Solver {
public:
    explicit AStarSolver(AStarParams p) : p_(std::move(p)) {}
    std::string name() const override { return "astar"; }
    std::vector<std::string> columns() const override {
        return {"decoder", "ub", "cost", "optimal", "ub_proven", "lower_bound", "states", "time"};
    }
    Result solve(const Instance& I) override;

private:
    AStarParams p_;
};

}  // namespace paintshop
