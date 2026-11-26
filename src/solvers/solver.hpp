#pragma once

#include <string>
#include <vector>

#include "core/instance.hpp"
#include "utils/result.hpp"

namespace paintshop {

// Common interface of all solution methods. Each solver receives its parameters in the constructor and reports one
// result row (cost, validity check, time and method-specific statistics) with a fixed set of columns.
class Solver {
public:
    virtual ~Solver() = default;
    virtual std::string name() const = 0;
    virtual std::vector<std::string> columns() const = 0;
    virtual Result solve(const Instance& I) = 0;
};

}  // namespace paintshop
