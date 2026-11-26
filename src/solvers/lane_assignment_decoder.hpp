#pragma once

#include <array>
#include <cstdint>
#include <utility>
#include <vector>

#include "core/instance.hpp"

namespace paintshop {

// Decoder of a lane assignment a[u] (lane of each car of the input sequence): computes the retrieval schedule that
// minimizes color changes for that assignment. The state is (u, cars retrieved from each lane, current color); the
// search runs layer by layer (one operation per layer), keeps the cheapest copy of each state, and ranks states by
// cost + fragmentation bound of each lane's remaining sequence. With width B = infinity it is exact; with a finite
// width it is a beam search over retrieval schedules.
class LaneAssignmentDecoder {
public:
    static constexpr int kMaxLanes = 16;

    explicit LaneAssignmentDecoder(const Instance& I) : I_(I) {}

    // Cost of assignment a with width B; if ops != nullptr, also returns the operations ('S', lane) / ('R', lane)
    // (greedy retrievals are implicit and replayed by verify_operations).
    int evaluate(const std::vector<int>& a, int B, std::vector<std::pair<char, int>>* ops = nullptr);

private:
    struct St {
        int u, cur, g;
        std::array<uint16_t, kMaxLanes> r;  // cars retrieved from each lane
        double f;
        int par;
        int8_t op;
    };

    void build(const std::vector<int>& a);
    int lower_bound(const St& s) const;
    void normalize(St& s) const;
    int run(int B, std::vector<std::pair<char, int>>* ops);

    const Instance& I_;
    std::vector<int> A_;
    std::vector<std::vector<int>> Q_;       // Q[i] = initial content + cars assigned to lane i (colors)
    std::vector<std::vector<int>> stored_;  // stored[i][u] = length of Q[i] available after storing u cars
    std::vector<std::vector<std::vector<int>>> blk_;  // blk[i][r][c] = blocks of color c in Q[i][r..]
};

}  // namespace paintshop
