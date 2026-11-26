#pragma once

#include <deque>
#include <string>
#include <vector>

namespace paintshop {

// Paint shop instance with a multi-lane FIFO buffer (Stappert et al., EJOR 2026).
// Colors are numbered 1..C; 0 means "no color" (before the first car leaves the buffer).
struct Instance {
    std::string path;
    int C = 0;                          // number of colors
    int N = 0;                          // number of cars in the input sequence
    int L = 0;                          // number of lanes
    std::vector<int> W;                 // capacity of each lane
    std::vector<int> seq;               // input sequence of colors
    std::vector<std::deque<int>> init;  // initial content of each lane, front to back

    int total_capacity() const;
};

// Reads a .mix file:
//   line 1: number of cars of each color (its length gives C)
//   line 2: capacity of each lane (its length gives L)
//   line 3: input sequence
//   lines 4..: initial content of each lane, front to back (only in the initially filled set; zeros are padding)
Instance read_instance(const std::string& path);

}  // namespace paintshop
