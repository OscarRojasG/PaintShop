#include "core/bounds.hpp"

#include <algorithm>

namespace paintshop {

SuffixColors suffix_colors(const Instance& I) {
    SuffixColors suffix(I.N + 1, std::vector<int>(I.C + 1, 0));
    for (int n = I.N - 1; n >= 0; n--) {
        suffix[n] = suffix[n + 1];
        suffix[n][I.seq[n]] = 1;
    }
    return suffix;
}

int remaining_colors_bound(const Instance& I, const SuffixColors& suffix, const State& s) {
    std::vector<char> has(I.C + 1, 0);
    for (auto& d : s.lane)
        for (int x : d) has[x] = 1;
    for (int c = 1; c <= I.C; c++)
        if (suffix[s.u][c]) has[c] = 1;
    int lb = 0;
    for (int c = 1; c <= I.C; c++)
        if (has[c] && c != s.cur) lb++;
    return lb;
}

int fragmentation_bound(const Instance& I, const SuffixColors& suffix, const State& s) {
    return fragmentation_bound(I.C, suffix, s.u, s.cur, s.lane, [](int x) { return x; });
}

int lane_transitions(const State& s) {
    int tr = 0;
    for (auto& d : s.lane) {
        int prev = -1;
        for (int x : d) {
            if (prev >= 0 && x != prev) tr++;
            prev = x;
        }
    }
    return tr;
}

}  // namespace paintshop
