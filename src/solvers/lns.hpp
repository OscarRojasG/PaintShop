#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "core/state.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Large neighborhood search with a beam search as repair operator.
//
// A solution is the list of decisions of the beam search (store in lane i / retrieve from lane i); the forced greedy
// retrievals are applied after each decision. The search starts from the beam search solution (fragtr guide, width
// beta). Each iteration:
//   1. destroy: picks a window of consecutive decisions [i, j);
//   2. repair: runs a beam search (width repair_width) from the state before decision i and keeps the paths that
//      reach a state equal to the state before decision j, up to a permutation of identical lanes;
//   3. the cheapest path replaces the window if it is not worse; the decisions after j are kept (with the lanes
//      permuted). Since the state at j is the same, the rest of the solution stays feasible and keeps its cost.
// When j is the end of the solution, any complete state is accepted (the tail is rebuilt freely).
struct LnsParams {
    int beta = 1000;          // width of the initial beam search
    int repair_width = 200;   // width of the repair beam search
    int window_min = 10;      // window length in decisions
    int window_max = 40;
    double time_limit = 60;   // seconds, including the initial beam search
    long long max_iterations = 0;  // if > 0, stop after this many iterations instead of the clock
    int seed = 1;
    std::string repair_guide = "target";  // target | frag
};

class LnsSolver : public Solver {
public:
    explicit LnsSolver(LnsParams p) : p_(std::move(p)) {}
    std::string name() const override { return "lns"; }
    Result solve(const Instance& I) override;

private:
    LnsParams p_;
};

}  // namespace paintshop
