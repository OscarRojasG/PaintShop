// Paint shop problem with a multi-lane FIFO buffer (fully flexible variant of Stappert et al., EJOR 2026).
// Usage: paintshop <solver> <instance.mix> [--option value ...]
// Prints one line: "<instance> <solver> key=value ..." (see scripts/analysis/common.py for the parser).
#include <cstdio>
#include <exception>
#include <string>

#include "core/instance.hpp"
#include "solvers/factory.hpp"
#include "utils/options.hpp"

int main(int argc, char** argv) {
    using namespace paintshop;
    if (argc < 3) {
        std::fprintf(stderr, "Usage: %s <solver> <instance.mix> [--option value ...]\n\n%s", argv[0],
                     solvers_usage().c_str());
        return 2;
    }
    try {
        std::string solver_name = argv[1];
        Options opt(argc, argv, 3);
        auto solver = make_solver(solver_name, opt);
        Instance inst = read_instance(argv[2]);
        Result r = solver->solve(inst);
        std::printf("%s\n", r.to_line(inst.path, solver->name()).c_str());
    } catch (const std::exception& e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
    return 0;
}
