#include "solvers/astar.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <unordered_map>
#include <utility>
#include <vector>

#include "core/bounds.hpp"
#include "core/solution.hpp"
#include "core/state.hpp"
#include "utils/timer.hpp"

namespace paintshop {

namespace {

// Packed state of the A*, in K bytes (fixed): u in bytes 0-1, the current color in byte 2, and lane i in bytes
// 3 + i*W ... 3 + i*W + W - 1 (W = lane capacity), front first, padded with 0 (colors are 1..255). A fixed size keeps the queue entries and
// the keys of the table of stored states small and free of separate allocations.
template <int K>
struct Packed {
    std::array<uint8_t, K> b{};
    bool operator==(const Packed& o) const { return b == o.b; }
};

template <int K>
struct PackedHash {
    size_t operator()(const Packed<K>& p) const noexcept {
        uint64_t h = 0;
        for (int i = 0; i < K; i += 8) {
            uint64_t w;
            std::memcpy(&w, p.b.data() + i, 8);
            h = (h ^ w) * 0x9E3779B97F4A7C15ULL;
            h ^= h >> 32;
        }
        return h;
    }
};

// View of a lane for fragmentation_bound (core/bounds.hpp), which is generic over the lane representation.
struct LaneView {
    const uint8_t *b, *e;
    const uint8_t* begin() const { return b; }
    const uint8_t* end() const { return e; }
};

template <int K>
Result search(const Instance& I, const AStarParams& p_) {
    using P = Packed<K>;
    const int C = I.C, L = I.L, N = I.N, W = I.W[0];
    const int UB = p_.ub;
    const long long maxst = p_.max_states_millions * 1000000LL;
    Timer timer;

    SuffixColors suffix = suffix_colors(I);

    // Operations on a packed state.
    auto u_of = [](const P& s) { return int(s.b[0]) | (int(s.b[1]) << 8); };
    auto set_u = [](P& s, int u) {
        s.b[0] = uint8_t(u & 0xff);
        s.b[1] = uint8_t(u >> 8);
    };
    auto lane = [&](P& s, int i) { return s.b.data() + 3 + i * W; };
    auto clane = [&](const P& s, int i) { return s.b.data() + 3 + i * W; };
    auto size = [&](const P& s, int i) {
        const uint8_t* l = clane(s, i);
        int n = 0;
        while (n < W && l[n] != 0) n++;
        return n;
    };
    auto store = [&](P& s, int i) {  // stores the next car at the back of lane i
        int u = u_of(s);
        lane(s, i)[size(s, i)] = uint8_t(I.seq[u]);
        set_u(s, u + 1);
    };
    auto retrieve = [&](P& s, int i) {  // retrieves the front of lane i; returns its color
        uint8_t* l = lane(s, i);
        int c = l[0];
        std::memmove(l, l + 1, W - 1);
        l[W - 1] = 0;
        return c;
    };
    auto same_lane = [&](const P& s, int i, int j) { return std::memcmp(clane(s, i), clane(s, j), W) == 0; };

    // Key: the state with its lanes in sorted order (symmetry between identical lanes).
    auto key = [&](const P& s) {
        P k = s;
        for (int i = 1; i < L; i++)  // insertion sort of the lanes (L is small)
            for (int j = i; j > 0 && std::memcmp(lane(k, j - 1), lane(k, j), W) > 0; j--) {
                uint8_t tmp[256];
                std::memcpy(tmp, lane(k, j - 1), W);
                std::memcpy(lane(k, j - 1), lane(k, j), W);
                std::memcpy(lane(k, j), tmp, W);
            }
        return k;
    };

    std::vector<LaneView> views(L);
    auto hval = [&](const P& s) {  // fragmentation bound (core/bounds.hpp)
        for (int i = 0; i < L; i++) views[i] = {clane(s, i), clane(s, i) + size(s, i)};
        return fragmentation_bound(C, suffix, u_of(s), s.b[2], views, [](uint8_t x) { return int(x); });
    };
    auto norm = [&](P& s) {  // forced greedy retrievals
        bool again = true;
        while (again) {
            again = false;
            for (int i = 0; i < L; i++)
                if (clane(s, i)[0] != 0 && clane(s, i)[0] == s.b[2]) {
                    retrieve(s, i);
                    again = true;
                    break;
                }
        }
    };
    auto empty_buffer = [&](const P& s) {
        for (int i = 0; i < L; i++)
            if (clane(s, i)[0] != 0) return false;
        return true;
    };

    Result r;
    r.add("ub", UB);
    // Priority queue on f = g + h (small integers): buckets.
    struct Entry {
        int g;
        P s;
    };
    std::vector<std::vector<Entry>> bucket(UB + 2);
    // Best g of every stored state and a pointer to the key of its parent, to rebuild the solution (the keys of an
    // unordered_map do not move when it grows).
    struct Info {
        int g;
        const P* parent;
    };
    std::unordered_map<P, Info, PackedHash<K>> best;
    best.reserve(1 << 20);
    P root;
    for (int i = 0; i < L; i++) {
        int n = 0;
        for (int x : I.init[i]) lane(root, i)[n++] = uint8_t(x);
    }
    norm(root);

    // Rebuilds the solution (every operation) that ends in the state with key `goal` and cost g. The chain of parent keys
    // gives the states of the path; since keys take the lanes in sorted order, the decision of each step is found by
    // trying every decision from the concrete state. The decisions are then replayed with the forced retrievals and
    // the cost is checked independently.
    auto rebuild = [&](const P* goal, int g) {
        std::vector<const P*> chain;
        for (const P* k = goal; k != nullptr; k = best.at(*k).parent) chain.push_back(k);
        std::reverse(chain.begin(), chain.end());
        std::vector<Move> decisions;
        P s = root;
        for (size_t j = 1; j < chain.size(); j++) {
            bool found = false;
            for (int i = 0; i < L && !found; i++)
                for (char op : {'S', 'R'}) {
                    P t = s;
                    if (op == 'S') {
                        if (u_of(t) >= N || size(t, i) >= W) continue;
                        store(t, i);
                    } else {
                        if (size(t, i) == 0) continue;
                        t.b[2] = uint8_t(retrieve(t, i));
                    }
                    norm(t);
                    if (key(t) == *chain[j]) {
                        decisions.push_back({op, i});
                        s = t;
                        found = true;
                        break;
                    }
                }
            if (!found) throw std::runtime_error("astar: cannot rebuild the solution");
        }
        Simulator R(I);
        State st;
        st.lane = to_lanes(I.init);
        R.greedy_retrieve(st);
        for (const Move& d : decisions) {
            if (d.op == 'S') R.store(st, d.lane);
            else R.retrieve(st, d.lane);
            R.greedy_retrieve(st);
        }
        if (st.cost != g || !R.done(st) || evaluate_solution(I, st.moves) != g)
            throw std::runtime_error("astar: rebuilt solution does not match its cost");
        return st.moves;
    };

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
    best[key(root)] = {0, nullptr};
    long long expanded = 0;
    for (int fv = h0; fv < UB; fv++) {
        while (!bucket[fv].empty()) {
            auto [g, s] = bucket[fv].back();
            bucket[fv].pop_back();
            auto it = best.find(key(s));
            if (it == best.end()) throw std::logic_error("astar: state in the queue without an entry");
            if (it->second.g < g) continue;  // stale entry: the state was reached later with a lower cost
            const P* skey = &it->first;
            if (u_of(s) == N && empty_buffer(s)) {
                // The solution is rebuilt within the measured time, as in the other solvers; only writing it to a
                // file (--solution-out) comes after.
                std::vector<Move> moves = rebuild(skey, g);
                r.add("cost", g);
                r.add("optimal", 1);
                r.add("states", expanded);
                r.add_fixed("time", timer.elapsed(), 2);
                if (!p_.solution_out.empty()) write_solution(p_.solution_out, moves);
                return r;
            }
            if (++expanded > maxst) {
                r.add("optimal", 0);
                r.add("lower_bound", fv);
                r.add("states", expanded);
                r.add_fixed("time", timer.elapsed(), 2);
                return r;
            }
            auto push = [&](P t, int ng) {
                norm(t);
                int nf = ng + hval(t);
                if (nf >= UB) return;
                P k = key(t);
                auto jt = best.find(k);
                if (jt != best.end() && jt->second.g <= ng) return;
                best[k] = {ng, skey};
                bucket[nf].push_back({ng, t});
            };
            // One decision per class of identical lanes (an earlier lane with the same content gives the same key).
            auto first_of_class = [&](int i) {
                for (int j = 0; j < i; j++)
                    if (same_lane(s, i, j)) return false;
                return true;
            };
            if (u_of(s) < N)
                for (int i = 0; i < L; i++)
                    if (size(s, i) < W && first_of_class(i)) {
                        P t = s;
                        store(t, i);
                        push(t, g);
                    }
            for (int i = 0; i < L; i++)
                if (size(s, i) > 0 && first_of_class(i)) {
                    P t = s;
                    int c = retrieve(t, i);
                    int ng = g + (c != t.b[2]);
                    t.b[2] = uint8_t(c);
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

}  // namespace

Result AStarSolver::solve(const Instance& I) {
    bool equal_w = std::all_of(I.W.begin(), I.W.end(), [&](int w) { return w == I.W[0]; });
    if (!equal_w) throw std::runtime_error("astar: lanes of different capacity are not supported (symmetry)");
    if (I.N > 65535 || I.C > 255) throw std::runtime_error("astar: at most 65535 cars and 255 colors");
    const int bytes = 3 + I.L * I.W[0];
    if (bytes <= 16) return search<16>(I, p_);
    if (bytes <= 32) return search<32>(I, p_);
    if (bytes <= 64) return search<64>(I, p_);
    throw std::runtime_error("astar: buffer too large for the packed state (L * capacity <= 61)");
}

}  // namespace paintshop
