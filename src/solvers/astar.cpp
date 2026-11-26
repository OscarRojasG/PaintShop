#include "solvers/astar.hpp"

#include <algorithm>
#include <set>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#include "utils/timer.hpp"

namespace paintshop {

Result AStarSolver::solve(const Instance& I) {
    const int C = I.C, L = I.L, N = I.N;
    const int UB = p_.ub;
    const long long maxst = p_.max_states_millions * 1000000LL;
    const std::string& dec = p_.decoder;
    if (dec != "full" && dec != "A" && dec != "B" && dec != "C") throw std::runtime_error("astar: unknown decoder " + dec);
    Timer timer;

    std::vector<std::vector<char>> suf(N + 1, std::vector<char>(C + 1, 0));
    for (int n = N - 1; n >= 0; n--) {
        suf[n] = suf[n + 1];
        suf[n][I.seq[n]] = 1;
    }
    struct S {
        int u, cur;
        std::vector<std::string> lane;  // colors encoded as 'A' + color, front first
    };
    auto key = [&](const S& s) {  // lanes sorted: symmetry between identical lanes
        std::string k;
        k += char(s.u);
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

    // Fragmentation bound (Spieckermann; Epping 2004, Lemma 7.1).
    auto hval = [&](const S& s) {
        std::vector<int> mx(C + 1, 0);
        for (auto& l : s.lane) {
            std::vector<int> cnt(C + 1, 0);
            for (size_t j = 0; j < l.size(); j++)
                if (j == 0 || l[j] != l[j - 1]) cnt[l[j] - 'A']++;
            for (int c = 1; c <= C; c++) mx[c] = std::max(mx[c], cnt[c]);
        }
        int h = 0;
        for (int c = 1; c <= C; c++) {
            if (mx[c] > 0) h += mx[c];
            else if (suf[s.u][c] && c != s.cur) h++;
        }
        return h;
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
    r.add("decoder", dec);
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
                r.add("cost", std::string("?"));
                r.add("optimal", 0);
                r.add("lower_bound", fv);
                r.add("ub", UB);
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
            // Retrieve the front of lane i in t, adding its color change to ng, and apply the greedy retrievals.
            auto pop_front = [&](S& t, int i, int& ng) {
                int c = t.lane[i][0] - 'A';
                t.lane[i].erase(0, 1);
                ng += (c != t.cur);
                t.cur = c;
                norm(t);
            };

            if (dec == "full") {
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
                continue;
            }

            // Restricted decoders.
            if (s.u < N) {
                std::set<std::string> tried;
                for (int i = 0; i < L; i++)
                    if (tried.insert(s.lane[i]).second) {
                        S t = s;
                        int ng = g;
                        if (dec == "A") {
                            if ((int)t.lane[i].size() >= I.W[i]) pop_front(t, i, ng);
                            t.lane[i] += char('A' + I.seq[t.u]);
                            t.u++;
                            push(t, ng);
                        } else if (dec == "B") {
                            for (int j = 0;; j++) {
                                if ((int)t.lane[i].size() < I.W[i]) {
                                    S t2 = t;
                                    t2.lane[i] += char('A' + I.seq[t2.u]);
                                    t2.u++;
                                    push(t2, ng);
                                }
                                if (t.lane[i].empty()) break;
                                pop_front(t, i, ng);
                            }
                        } else {  // C
                            for (int j = 0;; j++) {
                                {
                                    S t2 = t;
                                    int ng2 = ng;
                                    if ((int)t2.lane[i].size() >= I.W[i]) pop_front(t2, i, ng2);
                                    t2.lane[i] += char('A' + I.seq[t2.u]);
                                    t2.u++;
                                    push(t2, ng2);
                                }
                                int bi = -1, bb = -1, bs = -1;
                                for (int k = 0; k < L; k++)
                                    if (!t.lane[k].empty()) {
                                        int b = 1;
                                        while (b < (int)t.lane[k].size() && t.lane[k][b] == t.lane[k][0]) b++;
                                        if (b > bb || (b == bb && (int)t.lane[k].size() > bs)) {
                                            bb = b;
                                            bs = t.lane[k].size();
                                            bi = k;
                                        }
                                    }
                                if (bi < 0) break;
                                pop_front(t, bi, ng);
                            }
                        }
                    }
            }
            std::set<std::string> triedR;
            if (s.u == N)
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
