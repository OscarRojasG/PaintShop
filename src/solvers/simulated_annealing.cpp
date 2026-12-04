#include "solvers/simulated_annealing.hpp"

#include <climits>
#include <cmath>
#include <deque>
#include <fstream>
#include <stdexcept>
#include <utility>

#include "core/solution.hpp"
#include "core/state.hpp"
#include "core/verify.hpp"
#include "solvers/lane_assignment_decoder.hpp"
#include "utils/timer.hpp"

namespace paintshop {

std::vector<int> SimulatedAnnealingSolver::greedy_assignment(const Instance& I) {
    const int L = I.L, N = I.N;
    std::vector<std::deque<int>> ln(L);
    for (int i = 0; i < L; i++) ln[i] = std::deque<int>(I.init[i].begin(), I.init[i].end());
    std::vector<int> a(N);
    int u = 0, cur = 0;
    auto can_store = [&]() {
        if (u >= N) return false;
        for (int i = 0; i < L; i++)
            if ((int)ln[i].size() < I.W[i]) return true;
        return false;
    };
    auto retrieve_one = [&]() {
        for (int i = 0; i < L; i++)
            if (!ln[i].empty() && ln[i].front() == cur) {
                ln[i].pop_front();
                return;
            }
        for (int i = 0; i < L; i++)
            if (!ln[i].empty()) {
                cur = ln[i].front();
                ln[i].pop_front();
                return;
            }
    };
    while (true) {
        bool empty = u >= N;
        for (auto& d : ln)
            if (!d.empty()) empty = false;
        if (empty) break;
        bool all_have = true;
        for (auto& d : ln)
            if (d.empty()) all_have = false;
        if (all_have || u >= N) retrieve_one();
        else
            while (can_store()) {
                int c = I.seq[u], best = -1;
                for (int i = 0; i < L; i++)
                    if ((int)ln[i].size() < I.W[i] && !ln[i].empty() && ln[i].back() == c) {
                        best = i;
                        break;
                    }
                if (best < 0)
                    for (int i = 0; i < L; i++)
                        if ((int)ln[i].size() < I.W[i] && (best < 0 || ln[i].size() < ln[best].size())) best = i;
                ln[best].push_back(c);
                a[u++] = best;
            }
    }
    return a;
}

Result SimulatedAnnealingSolver::solve(const Instance& I) {
    if (I.L > LaneAssignmentDecoder::kMaxLanes) throw std::runtime_error("sa: more than 16 lanes is not supported");
    const int N = I.N, L = I.L;
    LaneAssignmentDecoder D(I);
    Timer timer;
    const double T = p_.time_limit, T0 = p_.t0, Tf = p_.tf;
    const int Bs = p_.decoder_width, Bf = p_.final_width;
    std::mt19937_64 rng;
    rng.seed(p_.seed);

    // The time limit covers the whole run: the search stops early enough to leave time for the final decoding of the
    // best assignment, estimated by the time of the final decoding of the start.
    std::vector<int> a = greedy_assignment(I);
    std::vector<std::pair<char, int>> start_ops, ops;
    int g0, f0;
    double t_dec = timer.elapsed();
    if (p_.init_assignment.empty()) {
        g0 = f0 = D.evaluate(a, Bf, &start_ops);
    } else {
        g0 = D.evaluate(a, Bf);
        std::ifstream fa(p_.init_assignment);
        if (!fa) throw std::runtime_error("cannot open assignment file: " + p_.init_assignment);
        for (int u = 0; u < N; u++) fa >> a[u];
        t_dec = timer.elapsed();
        f0 = D.evaluate(a, Bf, &start_ops);
    }
    const double final_decoding = timer.elapsed() - t_dec;
    std::vector<int> start = a;
    int ca = D.evaluate(a, Bs);
    std::vector<int> best = a;
    int cb = ca;
    long long it = 0, acc = 0;
    std::uniform_real_distribution<double> U(0, 1);
    // Search interval [t_begin, t_end] of the clock; the temperature goes from T0 to Tf over it. With max_iterations
    // the clock counts iterations (reproducible runs) and the interval is [0, T].
    const bool by_iterations = p_.max_iterations > 0;
    const double t_begin = by_iterations ? 0 : timer.elapsed();
    const double t_end = by_iterations ? T : T - final_decoding;
    auto clock = [&]() { return by_iterations ? T * (double)it / p_.max_iterations : timer.elapsed(); };
    double tnow = 0;
    while ((tnow = clock()) < t_end) {
        double temp = T0 * std::pow(Tf / T0, (tnow - t_begin) / (t_end - t_begin));
        for (int rep = 0; rep < 20; rep++) {
            std::vector<int> b = a;
            int mv = rng() % 3;
            if (mv == 0) {  // reassign one car
                int u = rng() % N;
                int l = rng() % (L - 1);
                b[u] = l >= b[u] ? l + 1 : l;
            } else if (mv == 1) {  // swap the lanes of two cars
                int u = rng() % N, v = rng() % N;
                if (b[u] == b[v]) continue;
                std::swap(b[u], b[v]);
            } else {  // reassign a window of 1-5 consecutive cars
                int u = rng() % N, len = 1 + rng() % 5, l = rng() % L;
                for (int k = u; k < std::min(N, u + len); k++) b[k] = l;
            }
            int cbv = D.evaluate(b, Bs);
            it++;
            if (cbv <= ca || U(rng) < std::exp((ca - cbv) / temp)) {
                a = b;
                ca = cbv;
                acc++;
                if (ca < cb) {
                    cb = ca;
                    best = a;
                }
            }
        }
    }
    // The reported solution is never worse than the start; the start is not decoded again.
    int fin = f0;
    ops = start_ops;
    if (best != start) {
        std::vector<std::pair<char, int>> best_ops;
        int fb = D.evaluate(best, Bf, &best_ops);
        if (fb <= f0) {
            fin = fb;
            ops = best_ops;
        }
    }

    Result r;
    r.add_fixed("time_limit", T, 0);
    r.add("decoder_width", Bs);
    r.add("final_width", Bf);
    r.add_fixed("t0", T0, 3);
    r.add_fixed("tf", Tf, 3);
    r.add("seed", p_.seed);
    r.add("start", std::string(p_.init_assignment.empty() ? "greedy" : "file"));
    r.add("greedy_start", g0);
    r.add("best_search", cb);
    r.add("cost", fin);
    // Full solution: the decoder's operations plus the forced greedy retrievals.
    Simulator S(I);
    State full;
    full.lane = to_lanes(I.init);
    S.greedy_retrieve(full);
    for (auto [o, lane] : ops) {
        if (o == 'S') S.store(full, lane);
        else S.retrieve(full, lane);
        S.greedy_retrieve(full);
    }
    if (!p_.solution_out.empty()) write_solution(p_.solution_out, full.moves);
    r.add("valid", verify_operations(I, ops, fin) && evaluate_solution(I, full.moves) == fin);
    r.add("iterations", it);
    r.add("accepted", acc);
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

Result DecoderCheckSolver::solve(const Instance& I) {
    if (I.L > LaneAssignmentDecoder::kMaxLanes) throw std::runtime_error("sa-check: more than 16 lanes is not supported");
    const int N = I.N, L = I.L;
    LaneAssignmentDecoder D(I);
    Timer timer;
    std::mt19937_64 rng;
    rng.seed(7);
    std::vector<int> a = SimulatedAnnealingSolver::greedy_assignment(I);
    int diff50 = 0, diff500 = 0;
    long long s50 = 0, sex = 0;
    for (int k = 0; k < samples_; k++) {
        std::vector<int> b = a;
        for (int m = 0; m < 10; m++) b[rng() % N] = rng() % L;
        int ex = D.evaluate(b, INT_MAX / 4), c50 = D.evaluate(b, 50), c500 = D.evaluate(b, 500);
        diff50 += c50 != ex;
        diff500 += c500 != ex;
        s50 += c50;
        sex += ex;
    }
    Result r;
    r.add("samples", samples_);
    r.add("diff_width50", diff50);
    r.add("diff_width500", diff500);
    r.add("sum_width50", s50);
    r.add("sum_exact", sex);
    r.add_fixed("time", timer.elapsed(), 1);
    return r;
}

}  // namespace paintshop
