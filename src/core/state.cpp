#include "core/state.hpp"

#include <algorithm>

namespace paintshop {

std::string State::key(bool include_run) const {
    std::string k;
    k.reserve(256);
    k += std::to_string(u) + "|" + std::to_string(cur) + "|";
    for (auto& d : lane) {
        for (int x : d) k += char('A' + x);
        k += '/';
    }
    if (include_run) {
        k += last;
        k += std::to_string(run);
    }
    return k;
}

std::string State::canonical_key(const std::vector<int>& capacity, bool include_run) const {
    std::vector<std::string> l(lane.size());
    for (size_t i = 0; i < lane.size(); i++) {
        l[i] = std::to_string(capacity[i]) + ":";
        for (int x : lane[i]) l[i] += char('A' + x);
    }
    std::sort(l.begin(), l.end());
    std::string k = std::to_string(u) + "|" + std::to_string(cur) + "|";
    for (auto& x : l) k += x + '/';
    if (include_run) {
        k += last;
        k += std::to_string(run);
    }
    return k;
}

void Simulator::bump(State& s, char op) const {
    if (s.last == op) s.run++;
    else {
        s.last = op;
        s.run = 1;
    }
}

bool Simulator::can_retrieve(const State& s) const { return !(run_cap > 0 && s.last == 'R' && s.run >= run_cap); }

bool Simulator::can_store(const State& s) const { return !(run_cap > 0 && s.last == 'S' && s.run >= run_cap); }

bool Simulator::viable(const State& s) const {
    // With a run cap K, the f cars in the buffer and the m cars still to come need f + m retrievals. The m stores split
    // them into m + 1 runs of at most K retrievals each, the first one of at most K - r if the current run is a
    // retrieval run of length r. So the state can be completed iff f + m <= (K - r) + m K, i.e. f <= K - r + m (K - 1).
    // (Retrievals are always possible while f > 0, a full buffer only forces retrievals, and forced greedy retrievals
    // keep the condition: they lower both sides by one.)
    if (run_cap <= 0) return true;
    int f = fill(s);
    if (f == 0) return true;
    long long m = I.N - s.u;
    int r = s.last == 'R' ? s.run : 0;
    return f <= run_cap - r + m * (run_cap - 1);
}

void Simulator::retrieve(State& s, int i) const {
    bump(s, 'R');
    int c = s.lane[i].front();
    s.lane[i].pop_front();
    if (c != s.cur) s.cost++;
    s.cur = c;
    if (record) {
        s.moves.push_back({'R', i});
        s.out.push_back(c);
    }
}

void Simulator::store(State& s, int i) const {
    bump(s, 'S');
    s.lane[i].push_back(I.seq[s.u]);
    s.u++;
    if (record) s.moves.push_back({'S', i});
}

void Simulator::greedy_retrieve(State& s) const {
    bool again = true;
    while (again) {
        again = false;
        if (!can_retrieve(s)) break;
        for (int i = 0; i < I.L; i++)
            if (!s.lane[i].empty() && s.lane[i].front() == s.cur) {
                retrieve(s, i);
                again = true;
                break;
            }
    }
}

bool Simulator::done(const State& s) const {
    if (s.u < I.N) return false;
    for (auto& d : s.lane)
        if (!d.empty()) return false;
    return true;
}

int Simulator::fill(const State& s) const {
    int f = 0;
    for (auto& d : s.lane) f += d.size();
    return f;
}

int max_exclusive_run(const std::vector<Move>& moves) {
    int mx = 0, run = 0;
    char prev = 0;
    for (auto& m : moves) {
        run = (m.op == prev) ? run + 1 : 1;
        prev = m.op;
        mx = std::max(mx, run);
    }
    return mx;
}

std::vector<int> lane_assignment(const std::vector<Move>& moves) {
    std::vector<int> a;
    for (auto& m : moves)
        if (m.op == 'S') a.push_back(m.lane);
    return a;
}

}  // namespace paintshop
