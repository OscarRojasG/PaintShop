#include "solvers/lane_assignment_decoder.hpp"

#include <algorithm>
#include <climits>
#include <cstdlib>
#include <stdexcept>

namespace paintshop {

void LaneAssignmentDecoder::build(const std::vector<int>& a) {
    const int L = I_.L, N = I_.N, C = I_.C;
    if ((int)I_.init.size() > kMaxLanes || N + I_.total_capacity() > 65535)
        throw std::runtime_error("decoder: instance too large (more than 16 lanes or 65535 cars)");
    Q_.assign(L, {});
    stored_.assign(L, std::vector<int>(N + 1));
    for (int i = 0; i < L; i++) Q_[i] = std::vector<int>(I_.init[i].begin(), I_.init[i].end());
    for (int i = 0; i < L; i++) stored_[i][0] = I_.init[i].size();
    for (int u = 0; u < N; u++) {
        Q_[a[u]].push_back(I_.seq[u]);
        for (int i = 0; i < L; i++) stored_[i][u + 1] = Q_[i].size();
    }
    blk_.assign(L, {});
    for (int i = 0; i < L; i++) {
        int n = Q_[i].size();
        blk_[i].assign(n + 1, std::vector<int>(C + 1, 0));
        for (int r = n - 1; r >= 0; r--) {
            blk_[i][r] = blk_[i][r + 1];
            if (r == n - 1 || Q_[i][r] != Q_[i][r + 1]) blk_[i][r][Q_[i][r]]++;
        }
    }
}

int LaneAssignmentDecoder::lower_bound(const St& s) const {
    int h = 0;
    for (int c = 1; c <= I_.C; c++) {
        int m = 0;
        for (int i = 0; i < I_.L; i++) m = std::max(m, blk_[i][s.r[i]][c]);
        h += m;
        if (c == s.cur && m > 0) h--;
    }
    return h;
}

// Forced greedy retrievals: take every front whose color equals the current color.
void LaneAssignmentDecoder::normalize(St& s) const {
    bool again = true;
    while (again) {
        again = false;
        for (int i = 0; i < I_.L; i++)
            if (s.r[i] < stored_[i][s.u] && Q_[i][s.r[i]] == s.cur) {
                s.r[i]++;
                again = true;
            }
    }
}

int LaneAssignmentDecoder::run(int B, std::vector<std::pair<char, int>>* ops) {
    const int L = I_.L, N = I_.N;
    St s0{};
    s0.u = 0;
    s0.cur = 0;
    s0.g = 0;
    s0.r.fill(0);
    s0.par = -1;
    s0.op = 0;
    normalize(s0);
    std::vector<std::vector<St>> layers;
    std::vector<St> cur{s0};
    s0.f = s0.g + lower_bound(s0);
    while (true) {
        if (ops) layers.push_back(cur);
        // Finished? All finished states lie in the same layer (N stores + all retrievals).
        for (auto& s : cur) {
            bool done = s.u == N;
            for (int i = 0; i < L && done; i++)
                if (s.r[i] < (int)Q_[i].size()) done = false;
            if (done) {
                int bi = -1;
                for (int k = 0; k < (int)cur.size(); k++) {
                    auto& t = cur[k];
                    bool d2 = t.u == N;
                    for (int i = 0; i < L && d2; i++)
                        if (t.r[i] < (int)Q_[i].size()) d2 = false;
                    if (d2 && (bi < 0 || t.g < cur[bi].g)) bi = k;
                }
                if (ops) {
                    ops->clear();
                    int li = layers.size() - 1, k = bi;
                    while (li > 0) {
                        auto& t = layers[li][k];
                        ops->push_back({t.op > 0 ? 'S' : 'R', std::abs(t.op) - 1});
                        k = t.par;
                        li--;
                    }
                    std::reverse(ops->begin(), ops->end());
                }
                return cur[bi].g;
            }
        }
        std::vector<St> nxt;
        nxt.reserve(cur.size() * (L + 1));
        for (int k = 0; k < (int)cur.size(); k++) {
            const St& s = cur[k];
            if (s.u < N) {
                int i = A_[s.u];
                if (stored_[i][s.u] - s.r[i] < I_.W[i]) {
                    St t = s;
                    t.u++;
                    t.par = k;
                    t.op = i + 1;
                    normalize(t);
                    t.f = t.g + lower_bound(t);
                    nxt.push_back(t);
                }
            }
            for (int j = 0; j < L; j++)
                if (s.r[j] < stored_[j][s.u]) {
                    St t = s;
                    int c = Q_[j][t.r[j]];
                    t.r[j]++;
                    t.g += (c != t.cur);
                    t.cur = c;
                    t.par = k;
                    t.op = -(j + 1);
                    normalize(t);
                    t.f = t.g + lower_bound(t);
                    nxt.push_back(t);
                }
        }
        // Duplicate detection on (u, r, cur), keeping the lowest cost.
        std::sort(nxt.begin(), nxt.end(), [&](const St& x, const St& y) {
            if (x.u != y.u) return x.u < y.u;
            if (x.cur != y.cur) return x.cur < y.cur;
            if (x.r != y.r) return x.r < y.r;
            return x.g < y.g;
        });
        std::vector<St> ded;
        for (auto& t : nxt)
            if (ded.empty() || ded.back().u != t.u || ded.back().cur != t.cur || ded.back().r != t.r) ded.push_back(t);
        if ((int)ded.size() > B) {
            // Strict total order (f, then the state, which is unique after duplicate detection), so that the kept
            // set does not depend on the standard library.
            std::nth_element(ded.begin(), ded.begin() + B, ded.end(), [](const St& x, const St& y) {
                if (x.f != y.f) return x.f < y.f;
                if (x.u != y.u) return x.u < y.u;
                if (x.cur != y.cur) return x.cur < y.cur;
                return x.r < y.r;
            });
            ded.resize(B);
        }
        if (ded.empty()) return INT_MAX / 2;
        cur.swap(ded);
    }
}

int LaneAssignmentDecoder::evaluate(const std::vector<int>& a, int B, std::vector<std::pair<char, int>>* ops) {
    A_ = a;
    build(a);
    return run(B, ops);
}

}  // namespace paintshop
