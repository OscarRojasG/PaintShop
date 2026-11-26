#include "core/verify.hpp"

#include <algorithm>
#include <deque>

namespace paintshop {

bool verify_output(const Instance& I, const State& s, int claimed) {
    std::vector<int> a = I.seq;
    for (auto& d : I.init)
        for (int x : d) a.push_back(x);
    std::vector<int> b = s.out;
    std::sort(a.begin(), a.end());
    std::sort(b.begin(), b.end());
    if (a != b) return false;
    int c = 0, cur = 0;
    for (int x : s.out) {
        if (x != cur) c++;
        cur = x;
    }
    return c == claimed;
}

bool verify_operations(const Instance& I, const std::vector<std::pair<char, int>>& ops, int claimed) {
    std::vector<std::deque<int>> ln(I.L);
    for (int i = 0; i < I.L; i++) ln[i] = std::deque<int>(I.init[i].begin(), I.init[i].end());
    int u = 0, cur = 0, cost = 0, outn = 0;
    auto greedy = [&]() {
        bool again = true;
        while (again) {
            again = false;
            for (int i = 0; i < I.L; i++)
                if (!ln[i].empty() && ln[i].front() == cur) {
                    ln[i].pop_front();
                    outn++;
                    again = true;
                }
        }
    };
    greedy();
    for (auto [o, i] : ops) {
        if (o == 'S') {
            if (u >= I.N || (int)ln[i].size() >= I.W[i]) return false;
            ln[i].push_back(I.seq[u++]);
        } else {
            if (ln[i].empty()) return false;
            int c = ln[i].front();
            ln[i].pop_front();
            cost += (c != cur);
            cur = c;
            outn++;
        }
        greedy();
    }
    for (auto& d : ln)
        if (!d.empty()) return false;
    return u == I.N && cost == claimed;
}

}  // namespace paintshop
