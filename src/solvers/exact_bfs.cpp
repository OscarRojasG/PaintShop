#include "solvers/exact_bfs.hpp"

#include <deque>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "utils/timer.hpp"

namespace paintshop {

Result ExactBfsSolver::solve(const Instance& I) {
    const int L = I.L, N = I.N;
    const bool greedy = !no_greedy_;
    Timer timer;
    struct S {
        int u, cur;
        std::vector<std::string> lane;  // colors encoded as 'A' + color, front first
    };
    auto key = [&](const S& s) {
        std::string k = std::to_string(s.u) + "," + std::to_string(s.cur) + ":";
        for (auto& l : s.lane) {
            k += l;
            k += '/';
        }
        return k;
    };
    auto norm = [&](S& s) {  // forced greedy retrievals
        if (!greedy) return;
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
    std::deque<std::pair<int, S>> dq;
    std::unordered_map<std::string, int> dist;
    S root{0, 0, std::vector<std::string>(L)};
    for (int i = 0; i < L; i++)
        for (int x : I.init[i]) root.lane[i] += char('A' + x);
    norm(root);
    dq.push_back({0, root});
    dist[key(root)] = 0;
    long long pops = 0;
    Result r;
    while (!dq.empty()) {
        auto [d, s] = dq.front();
        dq.pop_front();
        std::string k = key(s);
        if (dist[k] < d) continue;
        pops++;
        bool done = s.u == N;
        for (auto& l : s.lane)
            if (!l.empty()) done = false;
        if (done) {
            r.add("cost", d);
            r.add("states", pops);
            r.add_fixed("time", timer.elapsed(), 2);
            return r;
        }
        auto relax = [&](S t, int c) {
            norm(t);
            std::string kt = key(t);
            int nd = d + c;
            auto it = dist.find(kt);
            if (it != dist.end() && it->second <= nd) return;
            dist[kt] = nd;
            if (c == 0) dq.push_front({nd, t});
            else dq.push_back({nd, t});
        };
        if (s.u < N)
            for (int i = 0; i < L; i++)
                if ((int)s.lane[i].size() < I.W[i]) {
                    S t = s;
                    t.lane[i] += char('A' + I.seq[s.u]);
                    t.u++;
                    relax(t, 0);
                }
        for (int i = 0; i < L; i++)
            if (!s.lane[i].empty()) {
                S t = s;
                int c = t.lane[i][0] - 'A';
                t.lane[i].erase(0, 1);
                int cost = (c != t.cur);
                t.cur = c;
                relax(t, cost);
            }
    }
    r.add("cost", std::string("?"));
    r.add("states", pops);
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

}  // namespace paintshop
