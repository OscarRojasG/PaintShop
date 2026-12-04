#include "solvers/beam_search.hpp"

#include <algorithm>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <set>
#include <stdexcept>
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

// Decision that led to a beam state (store or non-greedy retrieval), linked to the decision of its parent.
// The forced greedy retrievals are not stored: they are reapplied when the solution is rebuilt.
struct Decision {
    int parent;
    char op;
    int lane;
};

struct Candidate {
    double score;
    std::string key;
    int order;           // generation order within the level (parents in beam order, then lanes, store first)
    uint64_t rank_hash;  // seeded hash of the key (random tie-break)
    int fill;            // cars in the buffer (tie-break "fill")
    State state;
    int parent;  // index in the decision trace of the state it was expanded from (-1 = root)
    char op;
    int lane;
};

}  // namespace

int BeamSearchSolver::search(const Instance& I, std::vector<Move>& decisions) {
    const std::string& h = p_.guide;
    // Tie-break: "progress" | "key" | "generation" | "fill" | "cost-high" | "random:<seed>".
    // Every level is one decision, and every state of a level has u + cost = level: a store adds one car (u + 1) and
    // costs nothing, the forced greedy retrievals cost nothing, and a chosen retrieval always changes the color (the
    // greedy retrievals were applied before it; the first car also counts as a change). So "progress" (most cars
    // stored first) is also "lowest cost first", and "cost-high" is "fewest cars stored first".
    const std::string& tb = p_.tie_break;
    const bool random_tb = tb.rfind("random:", 0) == 0;
    const uint64_t seed = random_tb ? std::stoull(tb.substr(7)) : 0;
    const bool full_sym = p_.symmetry == "full";
    auto seeded_hash = [&](const std::string& k) {  // FNV-1a, seeded (portable)
        uint64_t h = 1469598103934665603ULL ^ (seed * 0x9E3779B97F4A7C15ULL);
        for (unsigned char c : k) {
            h ^= c;
            h *= 1099511628211ULL;
        }
        return h;
    };
    Simulator S(I);
    S.run_cap = p_.run_cap;
    S.record = false;
    SuffixColors suffix = suffix_colors(I);

    const double w_tr = p_.tr_weight >= 0 ? p_.tr_weight : (h == "lbtr" || h == "fragtr") ? 1e-3 : 0;
    auto score = [&](const State& s) -> double {
        int tr = lane_transitions(s);
        int lb = 0;
        if (h == "frag" || h == "fragtr") lb = fragmentation_bound(I, suffix, s);
        else if (h != "none") lb = remaining_colors_bound(I, suffix, s);
        double v = s.cost + lb;
        v += w_tr * tr;
        return v;
    };
    // Strict total order on the candidates: score, then the tie-break criterion, then the state key. It makes the
    // selected set unique, independent of the standard library.
    enum class TB { progress, key, generation, fill, cost_high, random };
    const TB tb_rule = random_tb ? TB::random
                       : tb == "progress" ? TB::progress
                       : tb == "generation" ? TB::generation
                       : tb == "fill" ? TB::fill
                       : tb == "cost-high" ? TB::cost_high
                                         : TB::key;
    auto better = [&](const Candidate& a, const Candidate& b) {
        if (a.score != b.score) return a.score < b.score;
        switch (tb_rule) {
        case TB::progress:
            if (a.state.u != b.state.u) return a.state.u > b.state.u;
            break;
        case TB::generation: return a.order < b.order;
        case TB::fill:
            if (a.fill != b.fill) return a.fill < b.fill;
            break;
        case TB::cost_high:
            if (a.state.cost != b.state.cost) return a.state.cost > b.state.cost;
            break;
        case TB::random:
            if (a.rank_hash != b.rank_hash) return a.rank_hash < b.rank_hash;
            break;
        case TB::key: break;
        }
        return a.key < b.key;
    };

    // Optional per-level diagnostics (--stats-out): ties at the cut of the beam and diversity of the kept states.
    FILE* stats = nullptr;
    int level = 0;
    if (!p_.stats_out.empty()) {
        stats = std::fopen(p_.stats_out.c_str(), "w");
        if (!stats) throw std::runtime_error("cannot write " + p_.stats_out);
        std::fprintf(stats,
                     "level,candidates,kept,tie_size,tie_kept,distinct_parents,distinct_ancestors10,distinct_u,"
                     "distinct_u_cur,perm_dups\n");
    }

    std::vector<Decision> trace;
    State root;
    root.lane = to_lanes(I.init);
    S.greedy_retrieve(root);
    std::vector<State> beam{root};
    std::vector<int> beam_trace{-1};
    int best_trace = -2, bestc = INT_MAX;
    while (!beam.empty()) {
        std::vector<Candidate> cand;
        std::unordered_map<std::string, int> seen;  // key -> position in cand
        // Duplicate detection: among states with the same key (same future), keep the first one generated.
        seen.reserve(2 * I.L * beam.size());
        auto add = [&](State&& t, int parent, char op, int lane) {
            if (!S.viable(t)) return;
            std::string key = full_sym ? t.canonical_key(I.W, S.run_cap > 0) : t.key(S.run_cap > 0);
            // Every state of a level has u + cost = level, and states with the same key have the same u: a duplicate
            // has the same cost, and so the same score, as the state already kept, which stays (the first one).
            auto [it, inserted] = seen.try_emplace(key, (int)cand.size());
            if (!inserted) return;
            uint64_t rh = random_tb ? seeded_hash(key) : 0;
            int order = (int)cand.size();
            int fl = tb_rule == TB::fill ? S.fill(t) : 0;
            cand.push_back({score(t), std::move(key), order, rh, fl, std::move(t), parent, op, lane});
        };
        // Early stop: every state of a level has u + cost = level, so the complete states of this level (all of the
        // same cost) cost less than any complete state of a later level. The search stops at the first level with a
        // complete state and returns the first one in beam order: the same cost and solution as expanding until the
        // beam is empty (up to experiments-v10).
        for (size_t b = 0; b < beam.size(); b++)
            if (S.done(beam[b])) {
                bestc = beam[b].cost;
                best_trace = beam_trace[b];
                break;
            }
        if (best_trace != -2) break;
        for (size_t b = 0; b < beam.size(); b++) {
            const State& s = beam[b];
            // Store: one representative lane per class of identical lanes (same capacity and content).
            if (s.u < I.N && S.can_store(s)) {
                std::set<std::pair<int, Lane>> tried;
                for (int i = 0; i < I.L; i++)
                    if ((int)s.lane[i].size() < I.W[i]) {
                        auto k = std::make_pair(I.W[i], s.lane[i]);
                        if (tried.count(k)) continue;
                        tried.insert(k);
                        State t = s;
                        S.store(t, i);
                        S.greedy_retrieve(t);
                        add(std::move(t), beam_trace[b], 'S', i);
                    }
            }
            // Retrieve (greedy retrievals were already applied, so this always changes the color).
            std::set<std::pair<int, Lane>> triedR;  // identical lanes: same capacity and content
            if (S.can_retrieve(s))
                for (int i = 0; i < I.L; i++)
                    if (!s.lane[i].empty()) {
                        if (!triedR.insert({I.W[i], s.lane[i]}).second) continue;
                        State t = s;
                        S.retrieve(t, i);
                        S.greedy_retrieve(t);
                        add(std::move(t), beam_trace[b], 'R', i);
                    }
        }
        if (cand.empty()) break;
        int k = std::min((int)cand.size(), p_.beta);
        std::nth_element(cand.begin(), cand.begin() + (k - 1), cand.end(), better);
        std::sort(cand.begin(), cand.begin() + k, better);
        if (stats) {
            // Ties at the cut: candidates with the score of the last kept one; diversity of the kept states.
            double cut = cand[k - 1].score;
            int tie_size = 0, tie_kept = 0;
            for (int x = 0; x < (int)cand.size(); x++)
                if (cand[x].score == cut) {
                    tie_size++;
                    tie_kept += x < k;
                }
            // Ancestors 10 levels back: a beam that descends from few branches has few distinct ancestors.
            std::set<int> parents, us, ancestors;
            std::set<std::pair<int, int>> ucur;
            std::set<std::string> canon;  // kept states up to a permutation of lanes of equal capacity
            for (int x = 0; x < k; x++) {
                canon.insert(cand[x].state.canonical_key(I.W, S.run_cap > 0));
                parents.insert(cand[x].parent);
                int a = cand[x].parent;
                for (int d = 1; d < 10 && a >= 0; d++) a = trace[a].parent;
                ancestors.insert(a);
                us.insert(cand[x].state.u);
                ucur.insert({cand[x].state.u, cand[x].state.cur});
            }
            std::fprintf(stats, "%d,%zu,%d,%d,%d,%zu,%zu,%zu,%zu,%zu\n", level, cand.size(), k, tie_size, tie_kept,
                         parents.size(), ancestors.size(), us.size(), ucur.size(), k - canon.size());
        }
        level++;
        beam.clear();
        beam_trace.clear();
        for (int x = 0; x < k; x++) {
            trace.push_back({cand[x].parent, cand[x].op, cand[x].lane});
            beam_trace.push_back((int)trace.size() - 1);
            beam.push_back(std::move(cand[x].state));
        }
    }
    if (stats) std::fclose(stats);
    if (best_trace == -2) throw std::runtime_error("beam: no solution found");

    decisions.clear();
    for (int d = best_trace; d >= 0; d = trace[d].parent) decisions.push_back({trace[d].op, trace[d].lane});
    std::reverse(decisions.begin(), decisions.end());
    return bestc;
}

Result BeamSearchSolver::solve(const Instance& I) {
    Timer timer;
    const std::string& h = p_.guide;
    std::vector<Move> decisions;
    const int bestc = search(I, decisions);
    const double w_tr = p_.tr_weight >= 0 ? p_.tr_weight : (h == "lbtr" || h == "fragtr") ? 1e-3 : 0;

    // Rebuild the best solution by replaying its decisions with the forced greedy retrievals.
    Simulator R(I);
    R.run_cap = p_.run_cap;
    State best;
    best.lane = to_lanes(I.init);
    R.greedy_retrieve(best);
    for (const Move& d : decisions) {
        if (d.op == 'S') R.store(best, d.lane);
        else R.retrieve(best, d.lane);
        R.greedy_retrieve(best);
    }
    bool valid = best.cost == bestc && R.done(best) && verify_output(I, best, bestc) &&
                 evaluate_solution(I, best.moves) == bestc;

    if (!p_.assignment_out.empty()) {
        FILE* fo = std::fopen(p_.assignment_out.c_str(), "w");
        for (int a : lane_assignment(best.moves)) std::fprintf(fo, "%d ", a);
        std::fprintf(fo, "\n");
        std::fclose(fo);
    }
    if (!p_.solution_out.empty()) write_solution(p_.solution_out, best.moves);

    Result r;
    r.add("beta", p_.beta);
    r.add("guide", h);
    char w_buf[32];
    std::snprintf(w_buf, sizeof w_buf, "%g", w_tr);
    r.add("tr_weight", std::string(w_buf));
    r.add("run_cap", p_.run_cap);
    r.add("tie_break", p_.tie_break);
    r.add("cost", bestc);
    r.add("valid", valid);
    r.add_fixed("time", timer.elapsed(), 2);
    r.add("max_run", max_exclusive_run(best.moves));
    r.add("symmetry", p_.symmetry);
    return r;
}

}  // namespace paintshop
