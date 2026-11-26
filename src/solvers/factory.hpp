#pragma once

#include <memory>
#include <string>

#include "solvers/solver.hpp"
#include "utils/options.hpp"

namespace paintshop {

// Builds the solver named on the command line with its options (throws on unknown solvers or options).
std::unique_ptr<Solver> make_solver(const std::string& name, const Options& opt);

// Usage text listing every solver and its options.
std::string solvers_usage();

}  // namespace paintshop
