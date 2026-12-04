#include "solvers/greedy.hpp"

#include <climits>

#include "core/verify.hpp"
#include "utils/timer.hpp"

namespace paintshop {

namespace {

bool can_store_any(const Instance& I, const State& s) {
    if (s.u >= I.N) return false;
    for (int i = 0; i < I.L; i++)
        if ((int)s.lane[i].size() < I.W[i]) return true;
    return false;
}

// Greedy storage rule shared by both heuristics.
int greedy_storage_lane(const Instance& I, const State& s) {
    int c = I.seq[s.u], best = -1;
    for (int i = 0; i < I.L; i++)
        if ((int)s.lane[i].size() < I.W[i] && !s.lane[i].empty() && s.lane[i].back() == c) {
            best = i;
            break;
        }
    if (best < 0)
        for (int i = 0; i < I.L; i++)
            if ((int)s.lane[i].size() < I.W[i] && (best < 0 || s.lane[i].size() < s.lane[best].size())) best = i;
    return best;
}

void retrieve_one(const Instance& I, State& s, const Simulator& S) {
    for (int i = 0; i < I.L; i++)
        if (!s.lane[i].empty() && s.lane[i].front() == s.cur) {
            S.retrieve(s, i);
            return;
        }
    for (int i = 0; i < I.L; i++)
        if (!s.lane[i].empty()) {
            S.retrieve(s, i);
            return;
        }
}

}  // namespace

int PaperGreedySolver::algorithm2(const Instance& I, State* out) {
    Simulator S(I);
    State s;
    s.lane = to_lanes(I.init);
    while (!S.done(s)) {
        bool all_have = true;
        for (auto& d : s.lane)
            if (d.empty()) all_have = false;
        if (all_have || s.u >= I.N) retrieve_one(I, s, S);
        else {
            while (can_store_any(I, s)) S.store(s, greedy_storage_lane(I, s));
        }
    }
    if (out) *out = s;
    return s.cost;
}

int PaperGreedySolver::algorithm3(const Instance& I, double Fl, double Fu, State* out) {
    Simulator S(I);
    State s;
    s.lane = to_lanes(I.init);
    double C = I.total_capacity();
    int guard = 0;
    while (!S.done(s)) {
        double fr = S.fill(s) / C;
        if ((fr >= Fl && S.fill(s) > 0) || s.u >= I.N) retrieve_one(I, s, S);
        else {
            bool any = false;
            while (S.fill(s) / C <= Fu + 1e-12 && can_store_any(I, s)) {
                S.store(s, greedy_storage_lane(I, s));
                any = true;
            }
            if (!any) {
                if (S.fill(s) > 0) retrieve_one(I, s, S);
                else if (can_store_any(I, s)) S.store(s, greedy_storage_lane(I, s));
            }
        }
        if (++guard > 100000) return INT_MAX;
    }
    if (out) *out = s;
    return s.cost;
}

Result PaperGreedySolver::solve(const Instance& I) {
    Timer timer;
    State s2;
    int g2 = algorithm2(I, &s2);
    int best = INT_MAX;
    double bl = 0, bu = 0;
    for (int a = 0; a <= 100; a++)
        for (int b = 0; b <= 100; b++) {
            int c = algorithm3(I, a / 100.0, b / 100.0);
            if (c < best) {
                best = c;
                bl = a / 100.0;
                bu = b / 100.0;
            }
        }
    State s3;
    algorithm3(I, bl, bu, &s3);
    Result r;
    r.add("greedy", g2);
    r.add("valid_greedy", verify_output(I, s2, g2));
    r.add("greedy_fill", best);
    r.add_fixed("fl", bl, 2);
    r.add_fixed("fu", bu, 2);
    r.add("valid_fill", verify_output(I, s3, best));
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

int FillRateGreedySolver::run(const Instance& I, double Fu, double Fl, State* out) {
    Simulator S(I);
    State s;
    s.lane = to_lanes(I.init);
    int cap = I.total_capacity();
    bool storing = true;
    while (!S.done(s)) {
        S.greedy_retrieve(s);
        if (S.done(s)) break;
        int f = S.fill(s);
        bool can_store = s.u < I.N && f < cap;
        if (storing && (f >= Fu * cap - 1e-9 || !can_store)) storing = false;
        else if (!storing && (f <= Fl * cap + 1e-9) && can_store) storing = true;
        if (f == 0 && can_store) storing = true;
        if (storing && can_store) {
            S.store(s, greedy_storage_lane(I, s));
        } else {
            int i = 0;
            while (s.lane[i].empty()) i++;
            S.retrieve(s, i);
        }
    }
    if (out) *out = s;
    return s.cost;
}

Result FillRateGreedySolver::solve(const Instance& I) {
    Timer timer;
    int best = INT_MAX;
    double bu = 0, bl = 0;
    for (int a = 0; a <= 100; a++)
        for (int b = 0; b <= a; b++) {
            int c = run(I, a / 100.0, b / 100.0);
            if (c < best) {
                best = c;
                bu = a / 100.0;
                bl = b / 100.0;
            }
        }
    State s;
    run(I, bu, bl, &s);
    Result r;
    r.add("cost", best);
    r.add_fixed("fu", bu, 2);
    r.add_fixed("fl", bl, 2);
    r.add("valid", verify_output(I, s, best));
    r.add_fixed("time", timer.elapsed(), 2);
    return r;
}

}  // namespace paintshop
