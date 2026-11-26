#include "solvers/beam_search.hpp"

#include <algorithm>
#include <climits>
#include <cstdio>
#include <deque>
#include <set>
#include <unordered_set>
#include <utility>
#include <vector>

#include "core/bounds.hpp"
#include "core/state.hpp"
#include "core/verify.hpp"
#include "utils/timer.hpp"

namespace paintshop {

State BeamSearchSolver::search(const Instance& I) {
    const std::string& h = p_.guide;
    Simulator S(I);
    S.run_cap = p_.run_cap;
    SuffixColors suffix = suffix_colors(I);

    auto score = [&](const State& s) -> double {
        int tr = lane_transitions(s);
        int lb = 0;
        if (h == "frag" || h == "fragtr") lb = fragmentation_bound(I, suffix, s);
        else if (h != "none") lb = remaining_colors_bound(I, suffix, s);
        double v = s.cost + lb;
        if (S.run_cap > 0) {
            // With a run cap: penalize occupancy that could not drop to the cap before the input is exhausted.
            int f = S.fill(s);
            int excess = f - S.run_cap - (I.N - s.u);
            if (excess > 0) v += 0.5 * excess;
        }
        if (h == "lbtr" || h == "fragtr") v += 1e-3 * tr;
        return v;
    };

    State root;
    root.lane = I.init;
    S.greedy_retrieve(root);
    std::vector<State> beam{root};
    State best;
    int bestc = INT_MAX;
    while (!beam.empty()) {
        std::vector<std::pair<double, State>> cand;
        std::unordered_set<std::string> seen;
        auto add = [&](State&& t) {
            if (!S.viable(t)) return;
            std::string key = t.key();
            if (seen.insert(key).second) cand.push_back({score(t), std::move(t)});
        };
        for (auto& s : beam) {
            if (S.done(s)) {
                if (s.cost < bestc) {
                    bestc = s.cost;
                    best = s;
                }
                continue;
            }
            // Store: one representative lane per class of identical lanes (same capacity and content).
            if (s.u < I.N && S.can_store(s)) {
                std::set<std::pair<int, std::deque<int>>> tried;
                for (int i = 0; i < I.L; i++)
                    if ((int)s.lane[i].size() < I.W[i]) {
                        auto k = std::make_pair(I.W[i], s.lane[i]);
                        if (tried.count(k)) continue;
                        tried.insert(k);
                        State t = s;
                        S.store(t, i);
                        S.greedy_retrieve(t);
                        add(std::move(t));
                    }
            }
            // Retrieve (greedy retrievals were already applied, so this always changes the color).
            std::set<std::deque<int>> triedR;
            if (S.can_retrieve(s))
                for (int i = 0; i < I.L; i++)
                    if (!s.lane[i].empty()) {
                        if (triedR.count(s.lane[i])) continue;
                        triedR.insert(s.lane[i]);
                        State t = s;
                        S.retrieve(t, i);
                        S.greedy_retrieve(t);
                        add(std::move(t));
                    }
        }
        if (cand.empty()) break;
        int k = std::min((int)cand.size(), p_.beta);
        std::nth_element(cand.begin(), cand.begin() + (k - 1), cand.end(),
                         [](auto& a, auto& b) { return a.first < b.first; });
        beam.clear();
        for (int x = 0; x < k; x++) beam.push_back(std::move(cand[x].second));
    }
    best.cost = bestc;
    return best;
}

Result BeamSearchSolver::solve(const Instance& I) {
    Timer timer;
    const std::string& h = p_.guide;
    State best = search(I);
    int bestc = best.cost;

    if (!p_.assignment_out.empty()) {
        FILE* fo = std::fopen(p_.assignment_out.c_str(), "w");
        for (char c : best.asg) std::fprintf(fo, "%d ", (int)c);
        std::fprintf(fo, "\n");
        std::fclose(fo);
    }

    Result r;
    r.add("beta", p_.beta);
    r.add("guide", h);
    r.add("run_cap", p_.run_cap);
    r.add("cost", bestc);
    r.add("valid", verify_output(I, best, bestc));
    r.add_fixed("time", timer.elapsed(), 2);
    r.add("max_run", max_exclusive_run(best.ops));
    return r;
}

}  // namespace paintshop
