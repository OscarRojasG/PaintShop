#pragma once

#include <deque>
#include <string>
#include <vector>

#include "core/instance.hpp"

namespace paintshop {

// One operation of a solution: store the next car in a lane ('S') or retrieve the front of a lane ('R').
struct Move {
    char op;
    int lane;
};

// Search state of the fully flexible variant: next car to store, lane contents, color of the last car that left,
// and the number of color changes so far.
struct State {
    int u = 0;     // number of cars of the input sequence already stored
    int cur = 0;   // color of the last car that left the buffer (0 = none)
    int cost = 0;  // color changes so far (the first car counts as a change)
    std::vector<std::deque<int>> lane;
    char last = 0;  // type of the current exclusive run ('S' or 'R')
    int run = 0;    // length of the current exclusive run

    // Filled only when the simulator records (Simulator::record): every operation, including the forced greedy
    // retrievals, and the output sequence. They grow with N, so the beam search does not carry them.
    std::vector<Move> moves;
    std::vector<int> out;

    // Key used for duplicate detection: (u, cur, lanes) and, if include_run, the current exclusive run.
    // The run only matters when a run cap is active; otherwise two states with the same u, cur and lanes have the
    // same future and must be merged.
    std::string key(bool include_run) const;
    // Key with full lane symmetry: the lanes, each tagged with its capacity, in sorted order, so that states that
    // differ only by a permutation of lanes of equal capacity get the same key (Epping 2004, Sec. 7.2.2).
    std::string canonical_key(const std::vector<int>& capacity, bool include_run) const;
    std::vector<int> canonical_order(const std::vector<int>& capacity) const;
};

// Transition model shared by the greedy heuristics, the beam search and the rolling-horizon DP.
// Retrieving a car whose color equals the current color is optimal (Stappert et al.), so greedy_retrieve
// applies those moves until none is left.
class Simulator {
public:
    explicit Simulator(const Instance& inst) : I(inst) {}

    const Instance& I;
    int run_cap = 0;     // maximum length of an exclusive store/retrieve run (0 = unlimited)
    bool record = true;  // record moves and output in the state

    void retrieve(State& s, int i) const;
    void store(State& s, int i) const;
    void greedy_retrieve(State& s) const;

    bool can_retrieve(const State& s) const;
    bool can_store(const State& s) const;
    // With a run cap: whether the state can still be completed without exceeding the cap (exact test, see state.cpp).
    bool viable(const State& s) const;
    bool done(const State& s) const;
    int fill(const State& s) const;

private:
    void bump(State& s, char op) const;
};

// Maximum length of an exclusive run of stores or retrievals.
int max_exclusive_run(const std::vector<Move>& moves);

// Lane of every stored car, in input order.
std::vector<int> lane_assignment(const std::vector<Move>& moves);

}  // namespace paintshop
