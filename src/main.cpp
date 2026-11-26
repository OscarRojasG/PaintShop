// Paint shop problem with a multi-lane FIFO buffer (fully flexible variant of Stappert et al., EJOR 2026).
//   paintshop <solver> <instance.mix> [--option value ...]   runs a solver and prints one CSV row
//   paintshop header <solver>                               prints the CSV header of a solver
//   paintshop verify <instance.mix> <solution.csv>          checks a solution file and prints its cost
#include <cstdio>
#include <exception>
#include <string>

#include "core/instance.hpp"
#include "core/solution.hpp"
#include "solvers/factory.hpp"
#include "utils/options.hpp"

int main(int argc, char** argv) {
    using namespace paintshop;
    if (argc < 3) {
        std::fprintf(stderr, "%s", solvers_usage().c_str());
        return 2;
    }
    try {
        std::string command = argv[1];
        if (command == "header") {
            std::printf("%s\n", Result::csv_header(solver_columns(argv[2])).c_str());
            return 0;
        }
        if (command == "verify") {
            if (argc < 4) throw std::runtime_error("usage: paintshop verify <instance.mix> <solution.csv>");
            Instance inst = read_instance(argv[2]);
            std::string error;
            int cost = evaluate_solution(inst, read_solution(argv[3]), &error);
            if (cost < 0) {
                std::printf("valid=0 %s\n", error.c_str());
                return 1;
            }
            std::printf("valid=1 cost=%d\n", cost);
            return 0;
        }
        Options opt(argc, argv, 3);
        auto solver = make_solver(command, opt);
        Instance inst = read_instance(argv[2]);
        Result r = solver->solve(inst);
        std::printf("%s\n", r.csv_row(inst.path, solver->name(), solver->columns()).c_str());
    } catch (const std::exception& e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
    return 0;
}
