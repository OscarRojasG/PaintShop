#pragma once

#include <string>

#include "solvers/solver.hpp"

namespace paintshop {

// Rolling-horizon exact DP, adapted from Epping (2004, PhD thesis, ch. 8) to the fully flexible variant.
// Each window runs a 0-1 BFS over store/retrieve operations (forced greedy retrievals) until the next `window` cars
// are stored, expanding at most `max_states` states. Among the states that reach the end of the window (or, if the
// window was truncated, those with the most progress) it picks:
//   select = "cost"  : minimum cost, as in Epping (his ties are arbitrary; ours: fragmentation bound, then lane
//                      transitions);
//   select = "bound" : minimum cost + fragmentation bound (ties: transitions), our reinforcement.
// The first half of the window is executed and the procedure repeats.
// Deviations from Epping (ch. 8, Alg. 8.1): he uses operation mode B3 (one store and one retrieval per step, constant
// flow, 60 % occupancy) and plans the next l/2 cars of a lookahead of length l, with l/2 in {3, 5, 7}, executing the
// whole planned block; after a premature end (50000 states) the best state of the last complete layer is kept, i.e.
// the state with the most progress and the minimum cost (ties arbitrary). Here operations are fully flexible, and the
// DP plans `window` cars in {4, 6, 8} and executes the first half: the executed block has the same size as Epping's,
// but the decision also sees the rest of the lookahead. max_states = 50000 as in Epping.
// Lane symmetry: "full" (default) merges the states that differ only by a permutation of lanes, as Epping does by
// keeping the lanes in lexicographic order (Sec. 7.2.2); "local" (results up to experiments-v5) only generates one
// successor per class of identical lanes.
struct EppingParams {
    int window = 6;
    long long max_states = 50000;
    std::string select = "cost";    // "cost" or "bound"
    std::string symmetry = "full";  // "full" or "local"
    std::string solution_out = "";  // if set, writes the solution (see core/solution.hpp)
};

class EppingSolver : public Solver {
public:
    explicit EppingSolver(EppingParams p) : p_(std::move(p)) {}
    std::string name() const override { return "epping"; }
    std::vector<std::string> columns() const override {
        return {"select", "window", "max_states", "cost", "valid", "time", "windows", "truncated", "expanded",
                "symmetry"};
    }
    Result solve(const Instance& I) override;

private:
    EppingParams p_;
};

}  // namespace paintshop
