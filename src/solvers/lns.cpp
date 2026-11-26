#include "solvers/lns.hpp"

#include <algorithm>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <random>
#include <set>
#include <stdexcept>
#include <unordered_map>
#include <utility>

#include "core/bounds.hpp"
#include "core/solution.hpp"
#include "core/state.hpp"
#include "core/verify.hpp"
#include "utils/timer.hpp"

namespace paintshop {

namespace {

// Car identities in the lanes: cars of the input sequence are 0..N-1, cars initially in the buffer N, N+1, ...
using Ids = std::vector<std::deque<int>>;

void apply(const Simulator& S, State& s, const Move& d) {
    if (d.op == 'S') S.store(s, d.lane);
    else S.retrieve(s, d.lane);
    S.greedy_retrieve(s);
}

// Mirrors a decision on the car identities: a stored car enters at the back; cars that left (the decision and the
// forced retrievals) leave from the front.
void apply_ids(const State& after, int u_before, const Move& d, Ids& ids) {
    if (d.op == 'S') ids[d.lane].push_back(u_before);
    for (size_t l = 0; l < ids.size(); l++)
        while (ids[l].size() > after.lane[l].size()) ids[l].pop_front();
}

// States and car identities before every decision (index D = final state).
void replay(const Instance& I, const Simulator& S, const std::vector<Move>& dec, std::vector<State>& snaps,
            std::vector<Ids>& ids_at) {
    State s;
    s.lane = I.init;
    Ids ids(I.L);
    int next = I.N;
    for (int l = 0; l < I.L; l++)
        for (size_t k = 0; k < I.init[l].size(); k++) ids[l].push_back(next++);
    S.greedy_retrieve(s);
    for (int l = 0; l < I.L; l++)
        while (ids[l].size() > s.lane[l].size()) ids[l].pop_front();
    snaps.assign(1, s);
    ids_at.assign(1, ids);
    for (const Move& d : dec) {
        int u = s.u;
        apply(S, s, d);
        apply_ids(s, u, d, ids);
        snaps.push_back(s);
        ids_at.push_back(ids);
    }
}

struct Node {
    State s;
    Ids ids;
    std::vector<Move> path;
};

struct Candidate {
    double score;
    uint64_t hash;
    std::string key;
    Node node;
};

}  // namespace

Result LnsSolver::solve(const Instance& I) {
    Timer timer;
    const BeamSearchParams& bp = p_.start;
    const double w_tr = bp.tr_weight >= 0 ? bp.tr_weight : (bp.guide == "lbtr" || bp.guide == "fragtr") ? 1e-3 : 0;
    const double w_repair = p_.repair_tr_weight >= 0 ? p_.repair_tr_weight : w_tr;
    Simulator S(I);  // records the output, needed by the repair
    SuffixColors suffix = suffix_colors(I);
    std::mt19937_64 rng(p_.seed);
    const uint64_t hash_seed = 1469598103934665603ULL ^ ((uint64_t)p_.seed * 0x9E3779B97F4A7C15ULL);
    auto seeded_hash = [&](const std::string& k) {  // FNV-1a, seeded (portable)
        uint64_t h = hash_seed;
        for (unsigned char c : k) {
            h ^= c;
            h *= 1099511628211ULL;
        }
        return h;
    };

    BeamSearchSolver beam(bp);
    std::vector<Move> dec;
    const int init_cost = beam.search(I, dec);
    const double t_beam = timer.elapsed();

    std::vector<State> snaps;
    std::vector<Ids> ids_at;
    replay(I, S, dec, snaps, ids_at);
    if (snaps.back().cost != init_cost || !S.done(snaps.back())) throw std::runtime_error("lns: replay differs");
    int total_cars = I.N;
    for (auto& l : I.init) total_cars += (int)l.size();

    // Beam search from snaps[i] to the state before decision j with the same cars in the same positions (or to any
    // complete state if j is the end). Returns the cost at the target and the decisions, or INT_MAX if none.
    auto repair = [&](int i, int j, std::vector<Move>& best_path) {
        const State& t = snaps[j];
        const bool to_end = j == (int)dec.size();
        // Before the target, "cars" requires every car in the same position (and prunes with it); "colors" only
        // requires the same colors in every lane position (enough for the rest of the solution to stay feasible).
        const bool track = !to_end && p_.repair_target == "cars";
        State root = snaps[i];
        const size_t out0 = root.out.size();
        root.moves.clear();
        root.out.clear();
        // need[c] = cars of color c that leave between i and j (the same in every repair).
        std::vector<int> need(I.C + 1, 0);
        for (size_t k = out0; k < t.out.size(); k++) need[t.out[k]]++;
        const int need_total = (int)(t.out.size() - out0);
        // stay[k] = lane of car k at the target, or -1 if car k must leave before the target.
        std::vector<int> stay(total_cars, -1);
        if (track)
            for (int l = 0; l < I.L; l++)
                for (int k : ids_at[j][l]) stay[k] = l;
        // Behind a car that stays, no car can leave before the target; a car that stays must be in its lane.
        auto consistent = [&](const Ids& ids) {
            for (int l = 0; l < I.L; l++) {
                bool staying = false;
                for (int k : ids[l]) {
                    if (stay[k] >= 0) {
                        if (stay[k] != l) return false;
                        staying = true;
                    } else if (staying) return false;
                }
            }
            return true;
        };
        std::vector<int> left(I.C + 1);
        auto score = [&](const State& s) -> double {
            double v = s.cost + w_repair * lane_transitions(s);
            if (to_end || p_.repair_guide == "frag") return v + fragmentation_bound(I, suffix, s);
            int h = 0;  // colors other than the current one that still have to leave before the target
            for (int c = 1; c <= I.C; c++)
                if (left[c] > 0 && c != s.cur) h++;
            return v + h;
        };

        int best_cost = INT_MAX;
        std::vector<Node> nodes;
        nodes.push_back({root, ids_at[i], {}});
        while (!nodes.empty()) {
            std::vector<Candidate> cand;
            std::unordered_map<std::string, int> seen;  // key -> position in cand
            auto add = [&](Node&& n) {
                const State& s = n.s;
                if (s.cost >= best_cost) return;
                if (to_end) {
                    if (S.done(s)) {
                        best_cost = s.cost;
                        best_path = std::move(n.path);
                        return;
                    }
                } else {
                    if (s.u > t.u || (int)s.out.size() > need_total) return;
                    if (track && !consistent(n.ids)) return;
                    for (int c = 1; c <= I.C; c++) left[c] = need[c];
                    for (int x : s.out)
                        if (--left[x] < 0) return;
                    if ((int)s.out.size() == need_total) {
                        if (s.u == t.u && s.cur == t.cur && (track ? n.ids == ids_at[j] : s.lane == t.lane)) {
                            best_cost = s.cost;
                            best_path = std::move(n.path);
                        }
                        return;
                    }
                }
                // Duplicate detection: same state and, before the target, the same cars that must stay. Among
                // duplicates, the cheapest one is kept (the rest of the score depends only on the key).
                std::string key = s.key(false);
                if (track)
                    for (auto& d : n.ids) {
                        for (int k : d) key += std::to_string(stay[k]) + ",";
                        key += '/';
                    }
                double sc = score(s);
                auto it = seen.find(key);
                if (it == seen.end()) {
                    seen.emplace(key, (int)cand.size());
                    uint64_t h = seeded_hash(key);
                    cand.push_back({sc, h, std::move(key), std::move(n)});
                } else if (sc < cand[it->second].score) {
                    cand[it->second].score = sc;
                    cand[it->second].node = std::move(n);
                }
            };
            for (const Node& nd : nodes) {
                const State& s = nd.s;
                if (s.u < I.N && S.can_store(s)) {
                    std::set<std::pair<int, std::deque<int>>> tried;
                    for (int l = 0; l < I.L; l++)
                        if ((int)s.lane[l].size() < I.W[l]) {
                            // Identical lanes are interchangeable only when car identities do not matter.
                            if (to_end && !tried.insert({I.W[l], s.lane[l]}).second) continue;
                            if (track && stay[s.u] >= 0 && stay[s.u] != l) continue;
                            Node c{s, nd.ids, nd.path};
                            Move d{'S', l};
                            apply(S, c.s, d);
                            apply_ids(c.s, s.u, d, c.ids);
                            c.path.push_back(d);
                            add(std::move(c));
                        }
                }
                if (S.can_retrieve(s)) {
                    std::set<std::deque<int>> triedR;
                    for (int l = 0; l < I.L; l++)
                        if (!s.lane[l].empty()) {
                            if (to_end && !triedR.insert(s.lane[l]).second) continue;
                            if (track && stay[nd.ids[l].front()] >= 0) continue;
                            Node c{s, nd.ids, nd.path};
                            Move d{'R', l};
                            apply(S, c.s, d);
                            apply_ids(c.s, s.u, d, c.ids);
                            c.path.push_back(d);
                            add(std::move(c));
                        }
                }
            }
            if (cand.empty()) break;
            // Strict total order (score, seeded hash of the key, key): the kept set is unique.
            auto better = [](const Candidate& a, const Candidate& b) {
                if (a.score != b.score) return a.score < b.score;
                if (a.hash != b.hash) return a.hash < b.hash;
                return a.key < b.key;
            };
            int k = std::min((int)cand.size(), p_.repair_width);
            std::nth_element(cand.begin(), cand.begin() + (k - 1), cand.end(), better);
            nodes.clear();
            for (int x = 0; x < k; x++)
                if (cand[x].node.s.cost < best_cost) nodes.push_back(std::move(cand[x].node));
        }
        return best_cost;
    };

    long long it = 0, improvements = 0, accepted = 0, failed = 0;
    int cur_cost = init_cost;
    while (p_.max_iterations > 0 ? it < p_.max_iterations : timer.elapsed() < p_.time_limit) {
        it++;
        const int D = (int)dec.size();
        int len = p_.window_min + (int)(rng() % (uint64_t)(p_.window_max - p_.window_min + 1));
        len = std::min(len, D);
        const int i = (int)(rng() % (uint64_t)(D - len + 1));
        const int j = i + len;
        std::vector<Move> path;
        const int r = repair(i, j, path);
        if (r == INT_MAX) {
            failed++;
            continue;
        }
        const int old_window = snaps[j].cost;  // cost at j of the current solution (absolute)
        const bool to_end = j == D;
        if (r > old_window || (r == old_window && p_.accept == "improving")) continue;
        bool same = r == old_window && (int)path.size() == len;
        for (int k = 0; same && k < len; k++) same = path[k].op == dec[i + k].op && path[k].lane == dec[i + k].lane;
        if (same) continue;
        std::vector<Move> nd(dec.begin(), dec.begin() + i);
        nd.insert(nd.end(), path.begin(), path.end());
        if (!to_end) nd.insert(nd.end(), dec.begin() + j, dec.end());
        std::vector<State> ns;
        std::vector<Ids> nids;
        replay(I, S, nd, ns, nids);
        const int expected = to_end ? r : cur_cost - (old_window - r);
        if (!S.done(ns.back()) || ns.back().cost != expected) throw std::runtime_error("lns: inconsistent splice");
        if (expected < cur_cost) improvements++;
        accepted++;
        dec = std::move(nd);
        snaps = std::move(ns);
        ids_at = std::move(nids);
        cur_cost = expected;
    }

    const State& fin = snaps.back();
    if (!p_.solution_out.empty()) write_solution(p_.solution_out, fin.moves);
    char buf[32];
    Result r;
    r.add("beta", bp.beta);
    r.add("guide", bp.guide);
    std::snprintf(buf, sizeof buf, "%g", w_tr);
    r.add("tr_weight", std::string(buf));
    r.add("tie_break", bp.tie_break);
    r.add("repair_width", p_.repair_width);
    r.add("window", std::to_string(p_.window_min) + "-" + std::to_string(p_.window_max));
    r.add("repair_guide", p_.repair_guide);
    std::snprintf(buf, sizeof buf, "%g", w_repair);
    r.add("repair_tr_weight", std::string(buf));
    r.add("repair_target", p_.repair_target);
    r.add("accept", p_.accept);
    std::snprintf(buf, sizeof buf, "%g", p_.time_limit);
    r.add("time_limit", std::string(buf));
    r.add("seed", p_.seed);
    r.add("beam_cost", init_cost);
    r.add("cost", cur_cost);
    r.add("valid", S.done(fin) && verify_output(I, fin, cur_cost) && evaluate_solution(I, fin.moves) == cur_cost);
    r.add("iterations", it);
    r.add("accepted", accepted);
    r.add("improvements", improvements);
    r.add("failed", failed);
    r.add_fixed("time_beam", t_beam, 2);
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

}  // namespace paintshop
