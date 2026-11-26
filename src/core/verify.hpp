#pragma once

#include <utility>
#include <vector>

#include "core/instance.hpp"
#include "core/state.hpp"

namespace paintshop {

// The output must be a permutation of the input sequence plus the initial buffer content,
// and the number of color changes recomputed from the output must equal the claimed cost.
bool verify_output(const Instance& I, const State& s, int claimed);

// Replays a list of operations ('S', lane) / ('R', lane), applying the forced greedy retrievals after each one,
// and checks capacities, that every car leaves the buffer, and the claimed cost.
bool verify_operations(const Instance& I, const std::vector<std::pair<char, int>>& ops, int claimed);

}  // namespace paintshop
