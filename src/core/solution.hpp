#pragma once

#include <string>
#include <vector>

#include "core/instance.hpp"
#include "core/state.hpp"

namespace paintshop {

// Solution file: CSV with header "op,lane" and one row per operation, in order, including the greedy retrievals:
// op = S (store the next car of the input sequence in `lane`) or R (retrieve the front of `lane`); lanes from 0.
void write_solution(const std::string& path, const std::vector<Move>& moves);
std::vector<Move> read_solution(const std::string& path);

// Replays the operations exactly as given (no implicit moves) and checks every constraint: capacities, non-empty
// lanes on retrieval, all cars stored, buffer empty at the end. Returns the number of color changes, or -1 and an
// explanation in *error if the solution is infeasible.
int evaluate_solution(const Instance& I, const std::vector<Move>& moves, std::string* error = nullptr);

}  // namespace paintshop
