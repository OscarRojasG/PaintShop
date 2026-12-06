#include "core/solution.hpp"

#include <deque>
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace paintshop {

void write_solution(const std::string& path, const std::vector<Move>& moves) {
    std::ofstream f(path);
    if (!f) throw std::runtime_error("cannot write solution file: " + path);
    f << "op,lane\n";
    for (auto& m : moves) f << m.op << ',' << m.lane << '\n';
    f.close();
    if (!f) throw std::runtime_error("error while writing solution file: " + path);
}

std::vector<Move> read_solution(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open solution file: " + path);
    std::string line;
    std::getline(f, line);  // header
    std::vector<Move> moves;
    while (std::getline(f, line)) {
        if (line.empty()) continue;
        std::istringstream is(line);
        std::string op, lane;
        if (!std::getline(is, op, ',') || !std::getline(is, lane) || (op != "S" && op != "R"))
            throw std::runtime_error("malformed solution line: " + line);
        moves.push_back({op[0], std::stoi(lane)});
    }
    return moves;
}

int evaluate_solution(const Instance& I, const std::vector<Move>& moves, std::string* error) {
    auto fail = [&](const std::string& msg, size_t step) {
        if (error) *error = "step " + std::to_string(step) + ": " + msg;
        return -1;
    };
    std::vector<std::deque<int>> lane(I.L);
    for (int i = 0; i < I.L; i++) lane[i] = I.init[i];
    int u = 0, cur = 0, cost = 0;
    for (size_t t = 0; t < moves.size(); t++) {
        int i = moves[t].lane;
        if (i < 0 || i >= I.L) return fail("lane out of range", t);
        if (moves[t].op == 'S') {
            if (u >= I.N) return fail("store with an empty input", t);
            if ((int)lane[i].size() >= I.W[i]) return fail("store in a full lane", t);
            lane[i].push_back(I.seq[u++]);
        } else {
            if (lane[i].empty()) return fail("retrieve from an empty lane", t);
            int c = lane[i].front();
            lane[i].pop_front();
            if (c != cur) cost++;
            cur = c;
        }
    }
    if (u < I.N) return fail("not every car was stored", moves.size());
    for (auto& d : lane)
        if (!d.empty()) return fail("the buffer is not empty at the end", moves.size());
    if (error) error->clear();
    return cost;
}

}  // namespace paintshop
