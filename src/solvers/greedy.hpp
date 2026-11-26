#pragma once

#include "core/state.hpp"
#include "solvers/solver.hpp"

namespace paintshop {

// Greedy heuristics of Stappert et al. (EJOR 2026, supplementary material, Appendix J), implemented literally.
//   Greedy storage: the first non-full lane whose last car has the color of the incoming car; otherwise the least
//   occupied lane (ties: lowest index).
//   Retrieval: greedy (front color = current color) if possible; otherwise the non-empty lane with the lowest index.
// Algorithm 2 ("Greedy"): retrieve one car when every lane holds a car (or the input is exhausted); otherwise
// store greedily while some lane has room.
// Algorithm 3 ("Greedy based on fill rate"): alternate storing and retrieving phases controlled by two fill-rate
// thresholds (Fl, Fu). As in the paper, the best pair over a 101 x 101 grid is reported for each instance.
class PaperGreedySolver : public Solver {
public:
    std::string name() const override { return "greedy-paper"; }
    std::vector<std::string> columns() const override {
        return {"greedy", "valid_greedy", "greedy_fill", "fl", "fu", "valid_fill", "time"};
    }
    Result solve(const Instance& I) override;

    static int algorithm2(const Instance& I, State* out = nullptr);
    static int algorithm3(const Instance& I, double Fl, double Fu, State* out = nullptr);
};

// Our first reading of the fill-rate greedy (used in the pilot, before the supplementary material was available):
// storing phase until fill >= Fu, retrieving phase until fill <= Fl, best (Fu, Fl) with Fl <= Fu over a 101 x 101 grid.
class FillRateGreedySolver : public Solver {
public:
    std::string name() const override { return "greedy-fill"; }
    std::vector<std::string> columns() const override { return {"cost", "fu", "fl", "valid", "time"}; }
    Result solve(const Instance& I) override;

    static int run(const Instance& I, double Fu, double Fl, State* out = nullptr);
};

}  // namespace paintshop
