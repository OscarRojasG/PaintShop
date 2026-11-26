#pragma once

#include <cstdio>
#include <string>
#include <utility>
#include <vector>

namespace paintshop {

// Result of one run, printed as a single line: "<instance> <solver> key=value key=value ...".
// The analysis scripts (scripts/analysis) parse this format.
class Result {
public:
    void add(const std::string& key, const std::string& value) { fields_.push_back({key, value}); }
    void add(const std::string& key, int value) { add(key, std::to_string(value)); }
    void add(const std::string& key, long long value) { add(key, std::to_string(value)); }
    void add(const std::string& key, bool value) { add(key, std::string(value ? "1" : "0")); }
    // Formatted number, e.g. add_fixed("time", t, 2) -> "time=1.23".
    void add_fixed(const std::string& key, double value, int decimals) {
        char buf[64];
        std::snprintf(buf, sizeof buf, "%.*f", decimals, value);
        add(key, std::string(buf));
    }

    std::string to_line(const std::string& instance, const std::string& solver) const {
        std::string s = instance + " " + solver;
        for (auto& [k, v] : fields_) s += " " + k + "=" + v;
        return s;
    }

private:
    std::vector<std::pair<std::string, std::string>> fields_;
};

}  // namespace paintshop
