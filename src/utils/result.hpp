#pragma once

#include <cstdio>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

namespace paintshop {

// Result of one run, printed as one CSV row: instance, solver, then the columns declared by the solver
// (Solver::columns). Columns without a value are left empty.
class Result {
public:
    void add(const std::string& key, const std::string& value) { values_[key] = value; }
    void add(const std::string& key, int value) { add(key, std::to_string(value)); }
    void add(const std::string& key, long long value) { add(key, std::to_string(value)); }
    void add(const std::string& key, bool value) { add(key, std::string(value ? "1" : "0")); }
    // Formatted number, e.g. add_fixed("time", t, 2) -> "1.23".
    void add_fixed(const std::string& key, double value, int decimals) {
        char buf[64];
        std::snprintf(buf, sizeof buf, "%.*f", decimals, value);
        add(key, std::string(buf));
    }

    static std::string csv_header(const std::vector<std::string>& columns) {
        std::string s = "instance,solver";
        for (auto& c : columns) s += "," + c;
        return s;
    }

    std::string csv_row(const std::string& instance, const std::string& solver,
                        const std::vector<std::string>& columns) const {
        for (auto& [k, v] : values_) {
            bool known = false;
            for (auto& c : columns) known |= c == k;
            if (!known) throw std::logic_error("result field '" + k + "' is not a column of solver " + solver);
        }
        std::string s = instance + "," + solver;
        for (auto& c : columns) {
            auto it = values_.find(c);
            s += "," + (it == values_.end() ? std::string() : it->second);
        }
        return s;
    }

private:
    std::map<std::string, std::string> values_;
};

}  // namespace paintshop
