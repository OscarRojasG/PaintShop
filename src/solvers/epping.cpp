#include "solvers/epping.hpp"

#include <algorithm>
#include <climits>
#include <deque>
#include <set>
#include <tuple>
#include <unordered_map>
#include <utility>
#include <vector>

#include "core/bounds.hpp"
#include "core/solution.hpp"
#include "core/state.hpp"
#include "core/verify.hpp"
#include "utils/timer.hpp"

namespace paintshop {

namespace {

// Compact node of the window DP (the full State would use too much memory).
struct Node {
    int u, cur, cost;
    std::vector<std::string> lane;
    int parent;
    char op;
    int ln;
};

}  // namespace

Result EppingSolver::solve(const Instance& I) {
    Timer timer;
    const int w = p_.window;
    const long long M = p_.max_states;
    const bool by_bound = p_.select == "bound";
    Simulator S(I);   // executes the chosen operations (records the solution)
    Simulator Wn(I);  // search inside a window (no recording)
    Wn.record = false;
    SuffixColors suffix = suffix_colors(I);

    const bool full_sym = p_.symmetry == "full";
    auto key = [&](const State& s) {
        if (full_sym) return s.canonical_key(I.W, false);
        std::string k = std::to_string(s.u) + "|" + std::to_string(s.cur) + "|";
        for (auto& d : s.lane) {
            for (int x : d) k += char('A' + x);
            k += '/';
        }
        return k;
    };
    auto to_node = [&](const State& t, int par, char op, int ln) {
        Node n{t.u, t.cur, t.cost, std::vector<std::string>(I.L), par, op, ln};
        for (int i = 0; i < I.L; i++)
            for (int x : t.lane[i]) n.lane[i] += char(x);
        return n;
    };
    auto to_state = [&](const Node& n) {
        State t;
        t.u = n.u;
        t.cur = n.cur;
        t.cost = n.cost;
        t.lane.assign(I.L, {});
        for (int i = 0; i < I.L; i++)
            for (char x : n.lane[i]) t.lane[i].push_back(x);
        return t;
    };

    State cur_state;
    cur_state.lane = I.init;
    S.greedy_retrieve(cur_state);
    long long total_expanded = 0;
    int windows = 0, truncated = 0;
    while (!S.done(cur_state)) {
        int target = std::min(cur_state.u + w, I.N);
        windows++;
        std::vector<Node> nodes;
        std::unordered_map<std::string, int> best;
        std::deque<int> dq;
        State r = cur_state;
        r.moves.clear();
        r.out.clear();
        nodes.push_back(to_node(r, -1, 0, -1));
        best[key(r)] = 0;
        dq.push_back(0);
        long long expanded = 0;
        bool trunc = false;
        auto is_terminal = [&](const State& s) { return target < I.N ? s.u == target : S.done(s); };

        // 0-1 BFS over the window.
        while (!dq.empty()) {
            int id = dq.front();
            dq.pop_front();
            State s = to_state(nodes[id]);
            if (best[key(s)] != id) continue;
            if (is_terminal(s) && target == I.N) continue;  // finished
            if (++expanded > M) {
                trunc = true;
                break;
            }
            auto push = [&](State t, char op, int ln, int parent_cost) {
                std::string k = key(t);
                auto it = best.find(k);
                if (it != best.end() && nodes[it->second].cost <= t.cost) return;
                int nid = nodes.size();
                nodes.push_back(to_node(t, id, op, ln));
                best[k] = nid;
                if (t.cost == parent_cost) dq.push_front(nid);
                else dq.push_back(nid);
            };
            // Lanes in index order (local) or in canonical order (full). With full symmetry the successors, and so the
            // first of several equal-cost paths to a state (the one kept), do not depend on the numbering of the lanes:
            // the whole search, and the half window executed, is invariant to it. One representative lane per class of
            // identical lanes (same capacity and content).
            std::vector<int> order;
            if (full_sym) order = s.canonical_order(I.W);
            else
                for (int i = 0; i < I.L; i++) order.push_back(i);
            if (s.u < target) {
                std::set<std::pair<int, std::deque<int>>> tried;
                for (int i : order)
                    if ((int)s.lane[i].size() < I.W[i] && tried.insert({I.W[i], s.lane[i]}).second) {
                        State t = s;
                        Wn.store(t, i);
                        Wn.greedy_retrieve(t);
                        push(t, 'S', i, s.cost);
                    }
            }
            std::set<std::pair<int, std::deque<int>>> triedR;
            for (int i : order)
                if (!s.lane[i].empty() && triedR.insert({I.W[i], s.lane[i]}).second) {
                    State t = s;
                    Wn.retrieve(t, i);
                    Wn.greedy_retrieve(t);
                    push(t, 'R', i, s.cost);
                }
        }
        total_expanded += expanded;
        truncated += trunc;

        // Choose the end state of the window among the current best states.
        int pick = -1;
        // Order: the criterion of `select`, then the state key, so that the choice does not depend on the iteration
        // order of the hash table.
        std::tuple<double, int, int, std::string> bk{1e18, 0, 0, ""};
        int max_progress = -1;
        bool any_terminal = false;
        for (auto& [k, id] : best)
            if (is_terminal(to_state(nodes[id]))) any_terminal = true;
        // Progress: cars stored (or, in the last window, cars retrieved).
        auto progress = [&](const State& s) { return target < I.N ? s.u : s.u * 1000 - S.fill(s); };
        for (auto& [k, id] : best) max_progress = std::max(max_progress, progress(to_state(nodes[id])));
        for (auto& [k, id] : best) {
            const State s = to_state(nodes[id]);
            bool term = any_terminal ? is_terminal(s) : progress(s) == max_progress;
            if (!term) continue;
            int tr = lane_transitions(s);
            int lb = fragmentation_bound(I, suffix, s);
            std::tuple<double, int, int, std::string> v = by_bound ? std::make_tuple((double)s.cost + lb, tr, 0, k)
                                                                   : std::make_tuple((double)s.cost, lb, tr, k);
            if (pick < 0 || v < bk) {
                bk = v;
                pick = id;
            }
        }

        // Execute the first half of the window.
        std::vector<std::pair<char, int>> path;
        for (int id = pick; nodes[id].parent >= 0; id = nodes[id].parent) path.push_back({nodes[id].op, nodes[id].ln});
        std::reverse(path.begin(), path.end());
        int stop_u = (target == I.N) ? INT_MAX : cur_state.u + std::max(1, w / 2);
        for (auto& [op, ln] : path) {
            if (op == 'S') {
                if (cur_state.u >= stop_u) break;
                S.store(cur_state, ln);
            } else
                S.retrieve(cur_state, ln);
            S.greedy_retrieve(cur_state);
        }
    }

    if (!p_.solution_out.empty()) write_solution(p_.solution_out, cur_state.moves);

    Result res;
    res.add("select", p_.select);
    res.add("window", w);
    res.add("max_states", M);
    res.add("cost", cur_state.cost);
    res.add("valid", S.done(cur_state) && verify_output(I, cur_state, cur_state.cost) &&
                         evaluate_solution(I, cur_state.moves) == cur_state.cost);
    res.add_fixed("time", timer.elapsed(), 2);
    res.add("windows", windows);
    res.add("truncated", truncated);
    res.add("expanded", total_expanded);
    res.add("symmetry", p_.symmetry);
    return res;
}

}  // namespace paintshop
