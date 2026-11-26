#pragma once

#include "solvers/solver.hpp"

namespace paintshop {

// Exact solver by uniform-cost search with 0-1 costs (Dijkstra with a deque) over states
// (u, current color, lane contents). Retrieving a car of a different color costs 1; storing costs 0.
// Greedy retrievals are forced (optimal by Stappert et al.); `no_greedy` disables them to check that property.
// Practical for 2x2 buffers (about 0.1 s per instance); 3x3 needs the A* solver.
class ExactBfsSolver : public Solver {
public:
    explicit ExactBfsSolver(bool no_greedy) : no_greedy_(no_greedy) {}
    std::string name() const override { return "exact"; }
    std::vector<std::string> columns() const override { return {"no_greedy", "cost", "states", "time"}; }
    Result solve(const Instance& I) override;

private:
    bool no_greedy_;
};

}  // namespace paintshop
