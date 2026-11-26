#pragma once

#include <deque>
#include <string>
#include <vector>

#include "core/instance.hpp"

namespace paintshop {

// Search state of the fully flexible variant: next car to store, lane contents, color of the last car that left,
// and the number of color changes so far. It also records what is needed to verify and export a solution.
struct State {
    int u = 0;     // number of cars of the input sequence already stored
    int cur = 0;   // color of the last car that left the buffer (0 = none)
    int cost = 0;  // color changes so far (the first car counts as a change)
    std::vector<std::deque<int>> lane;

    std::vector<int> out;  // output sequence (for verification)
    std::string ops;       // 'S' = store, 'R' = retrieve (to measure exclusive runs)
    char last = 0;         // type of the current exclusive run ('S' or 'R')
    int run = 0;           // length of the current exclusive run
    std::string asg;       // lane of each stored car (to export the lane assignment)

    // Key used for duplicate detection: (u, cur, lanes, current run).
    std::string key() const;
};

// Transition model shared by the greedy heuristics, the beam search and the rolling-horizon DP.
// Retrieving a car whose color equals the current color is optimal (Stappert et al.), so greedy_retrieve
// applies those moves until none is left.
class Simulator {
public:
    explicit Simulator(const Instance& inst) : I(inst) {}

    const Instance& I;
    int run_cap = 0;  // maximum length of an exclusive store/retrieve run (0 = unlimited)

    void retrieve(State& s, int i) const;
    void store(State& s, int i) const;
    void greedy_retrieve(State& s) const;

    bool can_retrieve(const State& s) const;
    bool can_store(const State& s) const;
    // With a run cap, everything left in the buffer when the input is exhausted leaves in a single run.
    bool viable(const State& s) const;
    bool done(const State& s) const;
    int fill(const State& s) const;

private:
    void bump(State& s, char op) const;
};

// Maximum length of an exclusive run of stores or retrievals in an operation string.
int max_exclusive_run(const std::string& ops);

}  // namespace paintshop
