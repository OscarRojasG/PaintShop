#pragma once

#include <vector>

#include "core/instance.hpp"
#include "core/state.hpp"

namespace paintshop {

// suffix[n][c] = 1 if color c appears in seq[n..N-1].
using SuffixColors = std::vector<std::vector<int>>;
SuffixColors suffix_colors(const Instance& I);

// Lower bound on the remaining color changes: number of distinct colors left (buffer + input) other than the current one.
int remaining_colors_bound(const Instance& I, const SuffixColors& suffix, const State& s);

// Fragmentation lower bound (Spieckermann; Epping 2004, Lemma 7.1): sum over colors c of max_i (blocks of c in lane i),
// plus one for every color that only remains in the input and differs from the current one.
// Two blocks of the same color in a FIFO lane, separated by another color, cannot leave in the same run.
int fragmentation_bound(const Instance& I, const SuffixColors& suffix, const State& s);

// Number of color transitions inside the lanes (tie-breaker for the beam search and the rolling-horizon DP).
int lane_transitions(const State& s);

}  // namespace paintshop
