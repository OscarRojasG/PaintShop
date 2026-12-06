#pragma once

#include <string>

#include "solvers/solver.hpp"

namespace paintshop {

// Exact A* with the fragmentation bound (admissible), forced greedy retrievals, symmetry between identical lanes
// (lanes must have equal capacity) and pruning of every state with f >= ub, where ub is the cost of a known solution
// (e.g. from the beam search). If the search is exhausted without finding a cheaper solution, ub is optimal.
// Every stored state keeps a pointer to the key of its parent, so that the solution found (cheaper than ub) is rebuilt
// within the measured time, as in the other solvers, and optionally written (--solution-out). If ub is proven optimal,
// no cheaper solution exists and the optimal solution is the one that gave ub.
struct AStarParams {
    int ub = 0;
    long long max_states_millions = 200;
    std::string solution_out = "";  // if set and a solution cheaper than ub is found, writes it (core/solution.hpp)
};

class AStarSolver : public Solver {
public:
    explicit AStarSolver(AStarParams p) : p_(std::move(p)) {}
    std::string name() const override { return "astar"; }
    std::vector<std::string> columns() const override {
        return {"ub", "cost", "optimal", "ub_proven", "lower_bound", "states", "time"};
    }
    Result solve(const Instance& I) override;

private:
    AStarParams p_;
};

}  // namespace paintshop
