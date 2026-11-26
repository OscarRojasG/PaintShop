#pragma once

#include <random>
#include <string>
#include <vector>

#include "solvers/solver.hpp"

namespace paintshop {

// Simulated annealing over the lane assignment vector a[u], evaluated with LaneAssignmentDecoder (optimal retrieval
// schedule for the assignment, truncated to width `decoder_width` during the search and `final_width` at the end).
// The representation is complete: every solution of the flexible variant corresponds to some assignment.
// Moves: reassign one car, swap the lanes of two cars, or reassign a window of 1-5 consecutive cars.
// Metropolis acceptance with geometric cooling from t0 to tf over the time limit.
// Start: the greedy heuristic of Stappert et al. (Algorithm 2), or an assignment read from a file
// (e.g. exported by the beam search). The reported solution is never worse than the start.
struct SimulatedAnnealingParams {
    double time_limit = 60;   // CPU seconds (utils/timer.hpp)
    int decoder_width = 10;   // decoder width during the search
    int final_width = 5000;   // decoder width for the final evaluation
    double t0 = 0.5;          // initial temperature
    double tf = 0.01;         // final temperature
    int seed = 1;
    std::string init_assignment = "";  // optional file with the initial assignment (N integers)
    // If > 0, the "clock" of the cooling schedule and of the stopping rule is iterations / max_iterations * time_limit
    // instead of the CPU time. Makes runs reproducible (used by the regression tests).
    long long max_iterations = 0;
    std::string solution_out = "";  // if set, writes the solution (see core/solution.hpp)
};

class SimulatedAnnealingSolver : public Solver {
public:
    explicit SimulatedAnnealingSolver(SimulatedAnnealingParams p) : p_(std::move(p)) {}
    std::string name() const override { return "sa"; }
    std::vector<std::string> columns() const override {
        return {"time_limit", "decoder_width", "final_width", "t0", "tf", "seed", "start", "greedy_start",
                "best_search", "cost", "valid", "iterations", "accepted", "time"};
    }
    Result solve(const Instance& I) override;

    // Initial assignment from Stappert et al., Algorithm 2 (greedy storage; retrieve when every lane holds a car).
    static std::vector<int> greedy_assignment(const Instance& I);

private:
    SimulatedAnnealingParams p_;
};

// Checks the truncated decoder against the exact one (width = infinity) on random perturbations of the greedy
// assignment: reports how many evaluations differ with widths 50 and 500.
class DecoderCheckSolver : public Solver {
public:
    explicit DecoderCheckSolver(int samples) : samples_(samples) {}
    std::string name() const override { return "sa-check"; }
    std::vector<std::string> columns() const override {
        return {"samples", "diff_width50", "diff_width500", "sum_width50", "sum_exact", "time"};
    }
    Result solve(const Instance& I) override;

private:
    int samples_;
};

}  // namespace paintshop
