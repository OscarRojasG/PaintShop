#include "solvers/astar.hpp"

#include <algorithm>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "core/bounds.hpp"
#include "utils/timer.hpp"

namespace paintshop {

Result AStarSolver::solve(const Instance& I) {
    const int C = I.C, L = I.L, N = I.N;
    const int UB = p_.ub;
    const long long maxst = p_.max_states_millions * 1000000LL;
    Timer timer;

    SuffixColors suffix = suffix_colors(I);
    struct S {
        int u, cur;
        std::vector<std::string> lane;  // colors encoded as 'A' + color, front first
    };
    auto key = [&](const S& s) {  // lanes sorted: symmetry between identical lanes
        std::string k;
        k += char(s.u & 0xff);  // u in two bytes (N up to 65535)
        k += char(s.u >> 8);
        k += char(s.cur);
        std::vector<std::string> l = s.lane;
        std::sort(l.begin(), l.end());
        for (auto& x : l) {
            k += x;
            k += '/';
        }
        return k;
    };
    bool equal_w = std::all_of(I.W.begin(), I.W.end(), [&](int w) { return w == I.W[0]; });
    if (!equal_w) throw std::runtime_error("astar: lanes of different capacity are not supported (symmetry)");

    auto hval = [&](const S& s) {  // fragmentation bound (core/bounds.hpp)
        return fragmentation_bound(C, suffix, s.u, s.cur, s.lane, [](char x) { return x - 'A'; });
    };
    auto norm = [&](S& s) {  // forced greedy retrievals
        bool again = true;
        while (again) {
            again = false;
            for (int i = 0; i < L; i++)
                if (!s.lane[i].empty() && s.lane[i][0] - 'A' == s.cur) {
                    s.lane[i].erase(0, 1);
                    again = true;
                    break;
                }
        }
    };

    Result r;
    r.add("ub", UB);
    // Priority queue on f = g + h (small integers): buckets.
    std::vector<std::vector<std::pair<int, S>>> bucket(UB + 2);
    std::unordered_map<std::string, int> best;
    best.reserve(1 << 20);
    S root{0, 0, std::vector<std::string>(L)};
    for (int i = 0; i < L; i++)
        for (int x : I.init[i]) root.lane[i] += char('A' + x);
    norm(root);
    int h0 = hval(root);
    if (h0 >= UB) {
        r.add("cost", UB);
        r.add("optimal", 1);
        r.add("ub_proven", 1);
        r.add("states", 0);
        r.add_fixed("time", timer.elapsed(), 2);
        return r;
    }
    bucket[h0].push_back({0, root});
    best[key(root)] = 0;
    long long expanded = 0;
    for (int fv = h0; fv < UB; fv++) {
        while (!bucket[fv].empty()) {
            auto [g, s] = bucket[fv].back();
            bucket[fv].pop_back();
            auto it = best.find(key(s));
            if (it != best.end() && it->second < g) continue;
            bool done = s.u == N;
            for (auto& l : s.lane)
                if (!l.empty()) done = false;
            if (done) {
                r.add("cost", g);
                r.add("optimal", 1);
                r.add("states", expanded);
                r.add_fixed("time", timer.elapsed(), 2);
                return r;
            }
            if (++expanded > maxst) {
                r.add("optimal", 0);
                r.add("lower_bound", fv);
                r.add("states", expanded);
                r.add_fixed("time", timer.elapsed(), 2);
                return r;
            }
            auto push = [&](S t, int ng) {
                norm(t);
                int nf = ng + hval(t);
                if (nf >= UB) return;
                std::string k = key(t);
                auto jt = best.find(k);
                if (jt != best.end() && jt->second <= ng) return;
                best[k] = ng;
                bucket[nf].push_back({ng, std::move(t)});
            };
            if (s.u < N) {
                std::set<std::string> tried;
                for (int i = 0; i < L; i++)
                    if ((int)s.lane[i].size() < I.W[i] && tried.insert(s.lane[i]).second) {
                        S t = s;
                        t.lane[i] += char('A' + I.seq[s.u]);
                        t.u++;
                        push(t, g);
                    }
            }
            std::set<std::string> triedR;
            for (int i = 0; i < L; i++)
                if (!s.lane[i].empty() && triedR.insert(s.lane[i]).second) {
                    S t = s;
                    int c = t.lane[i][0] - 'A';
                    t.lane[i].erase(0, 1);
                    int ng = g + (c != t.cur);
                    t.cur = c;
                    push(t, ng);
                }
        }
    }
    // Search exhausted below ub: ub is optimal.
    r.add("cost", UB);
    r.add("optimal", 1);
    r.add("ub_proven", 1);
    r.add("states", expanded);
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

}  // namespace paintshop
