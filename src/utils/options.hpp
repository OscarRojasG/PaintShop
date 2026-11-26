#pragma once

#include <map>
#include <set>
#include <string>

namespace paintshop {

// Command-line options of the form --key value (or --flag, stored as "1").
class Options {
public:
    Options() = default;
    Options(int argc, char** argv, int first);

    bool has(const std::string& key) const;
    std::string get_string(const std::string& key, const std::string& def) const;
    int get_int(const std::string& key, int def) const;
    long long get_long(const std::string& key, long long def) const;
    double get_double(const std::string& key, double def) const;
    bool get_flag(const std::string& key) const;
    std::string require_string(const std::string& key) const;
    int require_int(const std::string& key) const;

    // Throws if an option outside `allowed` was given (catches typos in experiment scripts).
    void check_allowed(const std::set<std::string>& allowed) const;

private:
    std::map<std::string, std::string> values_;
};

}  // namespace paintshop
