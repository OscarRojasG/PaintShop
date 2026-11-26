#include "utils/options.hpp"

#include <stdexcept>

namespace paintshop {

Options::Options(int argc, char** argv, int first) {
    for (int i = first; i < argc; i++) {
        std::string a = argv[i];
        if (a.rfind("--", 0) != 0) throw std::runtime_error("unexpected argument: " + a);
        std::string key = a.substr(2);
        if (i + 1 < argc && std::string(argv[i + 1]).rfind("--", 0) != 0) values_[key] = argv[++i];
        else values_[key] = "1";
    }
}

bool Options::has(const std::string& key) const { return values_.count(key) > 0; }

std::string Options::get_string(const std::string& key, const std::string& def) const {
    auto it = values_.find(key);
    return it == values_.end() ? def : it->second;
}

int Options::get_int(const std::string& key, int def) const {
    auto it = values_.find(key);
    return it == values_.end() ? def : std::stoi(it->second);
}

long long Options::get_long(const std::string& key, long long def) const {
    auto it = values_.find(key);
    return it == values_.end() ? def : std::stoll(it->second);
}

double Options::get_double(const std::string& key, double def) const {
    auto it = values_.find(key);
    return it == values_.end() ? def : std::stod(it->second);
}

bool Options::get_flag(const std::string& key) const { return get_string(key, "0") != "0"; }

std::string Options::require_string(const std::string& key) const {
    if (!has(key)) throw std::runtime_error("missing required option --" + key);
    return get_string(key, "");
}

int Options::require_int(const std::string& key) const { return std::stoi(require_string(key)); }

void Options::check_allowed(const std::set<std::string>& allowed) const {
    for (auto& [k, v] : values_)
        if (!allowed.count(k)) throw std::runtime_error("unknown option --" + k);
}

}  // namespace paintshop
