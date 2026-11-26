#pragma once

#include <memory>
#include <string>
#include <vector>

#include "solvers/solver.hpp"
#include "utils/options.hpp"

namespace paintshop {

// Builds the solver named on the command line with its options (throws on unknown solvers or options).
std::unique_ptr<Solver> make_solver(const std::string& name, const Options& opt);

// Columns of the result row of a solver (without the instance and solver columns).
std::vector<std::string> solver_columns(const std::string& name);

// Usage text listing every solver and its options.
std::string solvers_usage();

}  // namespace paintshop
