#include "core/instance.hpp"

#include <fstream>
#include <sstream>
#include <stdexcept>

namespace paintshop {

int Instance::total_capacity() const {
    int c = 0;
    for (int w : W) c += w;
    return c;
}

Instance read_instance(const std::string& path) {
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open instance file: " + path);
    std::string line;
    std::vector<std::vector<int>> rows;
    while (std::getline(f, line)) {
        std::istringstream is(line);
        std::vector<int> r;
        int x;
        while (is >> x) r.push_back(x);
        if (!line.empty()) rows.push_back(r);
    }
    if (rows.size() < 3) throw std::runtime_error("malformed instance file: " + path);

    Instance I;
    I.path = path;
    I.C = rows[0].size();
    I.W = rows[1];
    I.L = I.W.size();
    I.seq = rows[2];
    I.N = I.seq.size();
    I.init.assign(I.L, {});
    for (int i = 0; i < I.L && 3 + i < (int)rows.size(); i++)
        for (int x : rows[3 + i])
            if (x > 0) I.init[i].push_back(x);
    return I;
}

}  // namespace paintshop
