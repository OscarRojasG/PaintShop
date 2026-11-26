#pragma once

#include <algorithm>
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
// Generic over the lane representation: `lanes` is a sequence of lanes, each a sequence of elements, and
// color(element) gives the color (1..C). This single definition is used by the beam search, Epping's DP and the A*.
template <class Lanes, class ColorOf>
int fragmentation_bound(int C, const SuffixColors& suffix, int u, int cur, const Lanes& lanes, ColorOf color) {
    std::vector<int> mx(C + 1, 0), cnt(C + 1);
    for (auto& d : lanes) {
        std::fill(cnt.begin(), cnt.end(), 0);
        int pr = -1;
        for (auto x : d) {
            int c = color(x);
            if (c != pr) cnt[c]++;
            pr = c;
        }
        for (int c = 1; c <= C; c++) mx[c] = std::max(mx[c], cnt[c]);
    }
    int lb = 0;
    for (int c = 1; c <= C; c++) {
        if (mx[c] > 0) lb += mx[c];
        else if (suffix[u][c] && c != cur) lb++;
    }
    return lb;
}

// Fragmentation bound of a State.
int fragmentation_bound(const Instance& I, const SuffixColors& suffix, const State& s);

// Number of color transitions inside the lanes (tie-breaker for the beam search and the rolling-horizon DP).
int lane_transitions(const State& s);

}  // namespace paintshop
