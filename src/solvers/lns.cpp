#include "solvers/lns.hpp"

#include <algorithm>
#include <climits>
#include <deque>
#include <random>
#include <set>
#include <stdexcept>
#include <unordered_set>
#include <utility>

#include "core/bounds.hpp"
#include "core/verify.hpp"
#include "solvers/beam_search.hpp"
#include "utils/timer.hpp"

namespace paintshop {

namespace {

// Decision encoding: d < 64 stores the next car in lane d; d >= 64 retrieves the front of lane d - 64.
constexpr uint8_t kRetrieve = 64;

State root_state(const Instance& I, const Simulator& S) {
    State s;
    s.lane = I.init;
    S.greedy_retrieve(s);
    return s;
}

void apply(const Simulator& S, State& s, uint8_t d) {
    if (d < kRetrieve) S.store(s, d);
    else S.retrieve(s, d - kRetrieve);
    S.greedy_retrieve(s);
}

// Recovers the decisions of a complete state produced by the beam search (stores from asg; for a retrieval, any lane
// whose front has the color that left gives the same state after the forced retrievals).
std::vector<uint8_t> extract_decisions(const Instance& I, const Simulator& S, const State& best) {
    State s = root_state(I, S);
    std::vector<uint8_t> dec;
    while (s.ops.size() < best.ops.size()) {
        uint8_t d;
        if (best.ops[s.ops.size()] == 'S') {
            d = (uint8_t)best.asg[s.u];
        } else {
            int c = best.out[s.out.size()];
            int lane = -1;
            for (int i = 0; i < I.L; i++)
                if (!s.lane[i].empty() && s.lane[i].front() == c) {
                    lane = i;
                    break;
                }
            if (lane < 0) throw std::runtime_error("lns: cannot replay the beam search solution");
            d = kRetrieve + lane;
        }
        apply(S, s, d);
        dec.push_back(d);
    }
    if (s.out != best.out) throw std::runtime_error("lns: replay of the beam search solution differs");
    return dec;
}

// snaps[k] = state before decision k (snaps[D] = final state).
std::vector<State> replay(const Instance& I, const Simulator& S, const std::vector<uint8_t>& dec) {
    std::vector<State> snaps;
    snaps.reserve(dec.size() + 1);
    State s = root_state(I, S);
    snaps.push_back(s);
    for (uint8_t d : dec) {
        apply(S, s, d);
        snaps.push_back(s);
    }
    return snaps;
}

// Car identities in the lanes: cars of the input are 0..N-1, initial cars N, N+1, ...
using Ids = std::vector<std::deque<int>>;

Ids initial_ids(const Instance& I) {
    Ids ids(I.L);
    int next = I.N;
    for (int i = 0; i < I.L; i++)
        for (size_t k = 0; k < I.init[i].size(); k++) ids[i].push_back(next++);
    return ids;
}

// Mirrors a decision applied to s (before: lane sizes of s before the decision) on the car identities.
void apply_ids(const State& s_after, int u_before, uint8_t d, Ids& ids) {
    if (d < kRetrieve) ids[d].push_back(u_before);
    for (size_t l = 0; l < ids.size(); l++)
        while (ids[l].size() > s_after.lane[l].size()) ids[l].pop_front();
}

std::vector<Ids> replay_ids(const Instance& I, const Simulator& S, const std::vector<uint8_t>& dec) {
    std::vector<Ids> out;
    out.reserve(dec.size() + 1);
    State s = root_state(I, S);
    Ids ids = initial_ids(I);
    for (size_t l = 0; l < ids.size(); l++)
        while (ids[l].size() > s.lane[l].size()) ids[l].pop_front();
    out.push_back(ids);
    for (uint8_t d : dec) {
        int u = s.u;
        apply(S, s, d);
        apply_ids(s, u, d, ids);
        out.push_back(ids);
    }
    return out;
}

struct Node {
    State s;
    Ids ids;
    std::vector<uint8_t> path;
};

struct Repair {
    int cost = INT_MAX;  // cost at the target (absolute)
    std::vector<uint8_t> path;
    std::vector<int> perm;
};

}  // namespace

Result LnsSolver::solve(const Instance& I) {
    if (I.L >= kRetrieve) throw std::runtime_error("lns: at most 63 lanes");
    Timer timer;
    Simulator S(I);
    SuffixColors suffix = suffix_colors(I);
    std::mt19937_64 rng(p_.seed);

    BeamSearchParams bp;
    bp.beta = p_.beta;
    bp.guide = "fragtr";
    BeamSearchSolver beam(bp);
    State b = beam.search(I);
    const int init_cost = b.cost;
    const double t_beam = timer.elapsed();

    std::vector<uint8_t> dec = extract_decisions(I, S, b);
    std::vector<State> snaps = replay(I, S, dec);
    std::vector<Ids> snap_ids = replay_ids(I, S, dec);
    const int total_cars = I.N + [&] {
        int n = 0;
        for (auto& d : I.init) n += (int)d.size();
        return n;
    }();
    if (snaps.back().cost != init_cost) throw std::runtime_error("lns: replayed cost differs");

    auto color_counts = [&](const std::vector<int>& out, size_t from) {
        std::vector<int> cnt(I.C + 1, 0);
        for (size_t k = from; k < out.size(); k++) cnt[out[k]]++;
        return cnt;
    };

    // Beam search from snaps[i] to a state equal to snaps[j] (or to any complete state if j is the end).
    auto repair = [&](int i, int j) {
        const State& t = snaps[j];
        const bool to_end = j == (int)dec.size();
        State root = snaps[i];
        const size_t out0 = root.out.size();
        root.ops.clear();
        root.asg.clear();
        // need[c] = cars of color c that leave between i and j in the current solution (and so in any repair).
        std::vector<int> need = color_counts(t.out, out0);
        int need_total = (int)(t.out.size() - out0);
        root.out.clear();
        // stay[k] = lane of car k at the target, or -1 if car k must leave before the target.
        std::vector<int> stay(total_cars, -1);
        if (!to_end)
            for (int l = 0; l < I.L; l++)
                for (int k : snap_ids[j][l]) stay[k] = l;
        // A lane is blocked once it holds a car that stays: cars behind it cannot leave before the target.
        auto consistent = [&](const Ids& ids) {
            if (to_end) return true;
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

        auto score = [&](const State& s, const std::vector<int>& left) -> double {
            double v = s.cost + 1e-3 * lane_transitions(s);
            if (to_end || p_.repair_guide == "frag") return v + fragmentation_bound(I, suffix, s);
            int h = 0;  // colors that still have to leave before the target, other than the current one
            for (int c = 1; c <= I.C; c++)
                if (left[c] > 0 && c != s.cur) h++;
            return v + h;
        };

        Repair best;
        std::vector<Node> beam_nodes;
        beam_nodes.push_back({root, snap_ids[i], {}});
        std::vector<int> left(I.C + 1);
        while (!beam_nodes.empty()) {
            std::vector<std::pair<double, Node>> cand;
            std::unordered_set<std::string> seen;
            auto add = [&](Node&& n) {
                State& s = n.s;
                if (s.cost >= best.cost) return;
                if (to_end) {
                    if (S.done(s)) {
                        best.cost = s.cost;
                        best.path = std::move(n.path);
                        return;
                    }
                } else {
                    if (s.u > t.u || (int)s.out.size() > need_total) return;
                    if (!consistent(n.ids)) return;
                    for (int c = 1; c <= I.C; c++) left[c] = need[c];
                    for (int x : s.out)
                        if (--left[x] < 0) return;
                    if ((int)s.out.size() == need_total) {
                        if (s.u != t.u || s.cur != t.cur) return;
                        std::vector<int> perm(I.L);
                        for (int l = 0; l < I.L; l++) perm[l] = l;
                        if (n.ids != snap_ids[j]) return;
                        if (perm.empty()) return;
                        best.cost = s.cost;
                        best.path = std::move(n.path);
                        best.perm = std::move(perm);
                        return;
                    }
                }
                std::string key = s.key();
                if (!to_end)  // states with the same colors can differ in which cars must stay
                    for (auto& d : n.ids) {
                        for (int k : d) key += std::to_string(stay[k]) + ",";
                        key += '/';
                    }
                if (!seen.insert(key).second) return;
                if (to_end) std::fill(left.begin(), left.end(), 0);
                double f = score(s, left);
                cand.push_back({f, std::move(n)});
            };
            for (auto& nd : beam_nodes) {
                const State& s = nd.s;
                if (s.u < I.N) {
                    std::set<std::pair<int, std::deque<int>>> tried;
                    for (int l = 0; l < I.L; l++)
                        if ((int)s.lane[l].size() < I.W[l]) {
                            auto k = std::make_pair(I.W[l], s.lane[l]);
                            if (to_end && !tried.insert(k).second) continue;
                            if (!to_end && stay[s.u] >= 0 && stay[s.u] != l) continue;
                            Node c{s, nd.ids, nd.path};
                            apply(S, c.s, (uint8_t)l);
                            apply_ids(c.s, s.u, (uint8_t)l, c.ids);
                            c.path.push_back((uint8_t)l);
                            add(std::move(c));
                        }
                }
                std::set<std::deque<int>> triedR;
                for (int l = 0; l < I.L; l++)
                    if (!s.lane[l].empty()) {
                        if (to_end && !triedR.insert(s.lane[l]).second) continue;
                        if (!to_end && stay[nd.ids[l].front()] >= 0) continue;
                        Node c{s, nd.ids, nd.path};
                        apply(S, c.s, kRetrieve + l);
                        apply_ids(c.s, s.u, kRetrieve + l, c.ids);
                        c.path.push_back(kRetrieve + l);
                        add(std::move(c));
                    }
            }
            if (cand.empty()) break;
            int k = std::min((int)cand.size(), p_.repair_width);
            std::nth_element(cand.begin(), cand.begin() + (k - 1), cand.end(),
                             [](auto& a, auto& b2) { return a.first < b2.first; });
            beam_nodes.clear();
            for (int x = 0; x < k; x++)
                if (cand[x].second.s.cost < best.cost) beam_nodes.push_back(std::move(cand[x].second));
        }
        return best;
    };

    long long it = 0, improvements = 0, accepted = 0, failed = 0;
    int cur_cost = init_cost;
    const int D0 = (int)dec.size();
    (void)D0;
    while (p_.max_iterations > 0 ? it < p_.max_iterations : timer.elapsed() < p_.time_limit) {
        it++;
        const int D = (int)dec.size();
        int len = p_.window_min + (int)(rng() % (unsigned)(p_.window_max - p_.window_min + 1));
        len = std::min(len, D);
        int i = (int)(rng() % (unsigned)(D - len + 1));
        int j = i + len;
        Repair r = repair(i, j);
        if (r.cost == INT_MAX) {
            failed++;
            continue;
        }
        const int old_window = snaps[j].cost;  // cost at j of the current solution (absolute)
        const bool to_end = j == D;
        if (r.cost > old_window) continue;
        std::vector<uint8_t> path_old(dec.begin() + i, dec.begin() + j);
        if (r.cost == old_window && r.path == path_old) continue;
        std::vector<uint8_t> nd(dec.begin(), dec.begin() + i);
        nd.insert(nd.end(), r.path.begin(), r.path.end());
        if (!to_end)
            for (int k = j; k < D; k++) {
                uint8_t d = dec[k];
                nd.push_back(d < kRetrieve ? (uint8_t)r.perm[d] : (uint8_t)(kRetrieve + r.perm[d - kRetrieve]));
            }
        std::vector<State> ns = replay(I, S, nd);
        std::vector<Ids> nids = replay_ids(I, S, nd);
        const int new_cost = ns.back().cost;
        const int expected = to_end ? r.cost : cur_cost - (old_window - r.cost);
        if (!S.done(ns.back()) || new_cost != expected) throw std::runtime_error("lns: inconsistent splice");
        if (new_cost < cur_cost) improvements++;
        accepted++;
        dec = std::move(nd);
        snaps = std::move(ns);
        snap_ids = std::move(nids);
        cur_cost = new_cost;
    }

    const State& fin = snaps.back();
    Result res;
    res.add("beta", p_.beta);
    res.add("repair_width", p_.repair_width);
    res.add("window", std::to_string(p_.window_min) + "-" + std::to_string(p_.window_max));
    res.add("repair_guide", p_.repair_guide);
    res.add_fixed("time_limit", p_.time_limit, 0);
    res.add("seed", p_.seed);
    res.add("beam_cost", init_cost);
    res.add("cost", cur_cost);
    res.add("valid", verify_output(I, fin, cur_cost) && S.done(fin));
    res.add("iterations", it);
    res.add("accepted", accepted);
    res.add("improvements", improvements);
    res.add("failed", failed);
    res.add_fixed("time_beam", t_beam, 2);
    res.add_fixed("time", timer.elapsed(), 2);
    return res;
}

}  // namespace paintshop
