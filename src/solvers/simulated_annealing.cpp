#include "solvers/simulated_annealing.hpp"

#include <climits>
#include <cmath>
#include <deque>
#include <fstream>
#include <stdexcept>
#include <utility>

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

    std::vector<int> a = greedy_assignment(I);
    int g0 = D.evaluate(a, Bf);
    if (!p_.init_assignment.empty()) {
        std::ifstream fa(p_.init_assignment);
        if (!fa) throw std::runtime_error("cannot open assignment file: " + p_.init_assignment);
        for (int u = 0; u < N; u++) fa >> a[u];
    }
    std::vector<int> start = a;
    int ca = D.evaluate(a, Bs);
    std::vector<int> best = a;
    int cb = ca;
    long long it = 0, acc = 0;
    std::uniform_real_distribution<double> U(0, 1);
    auto clock = [&]() { return p_.max_iterations > 0 ? T * (double)it / p_.max_iterations : timer.elapsed(); };
    double tnow = 0;
    while ((tnow = clock()) < T) {
        double temp = T0 * std::pow(Tf / T0, tnow / T);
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
    std::vector<std::pair<char, int>> ops;
    int fin = D.evaluate(best, Bf, &ops);
    {  // never worse than the start
        std::vector<std::pair<char, int>> ops0;
        int f0 = D.evaluate(start, Bf, &ops0);
        if (f0 < fin) {
            fin = f0;
            ops = ops0;
        }
    }

    Result r;
    r.add_fixed("time_limit", T, 0);
    r.add("decoder_width", Bs);
    r.add("final_width", Bf);
    r.add_fixed("t0", T0, 2);
    r.add_fixed("tf", Tf, 2);
    r.add("seed", p_.seed);
    r.add("greedy_start", g0);
    r.add("best_search", cb);
    r.add("cost", fin);
    r.add("valid", verify_operations(I, ops, fin));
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
