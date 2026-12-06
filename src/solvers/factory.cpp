#include "solvers/factory.hpp"

#include <set>
#include <stdexcept>

#include "solvers/astar.hpp"
#include "solvers/beam_search.hpp"
#include "solvers/epping.hpp"
#include "solvers/greedy.hpp"

namespace paintshop {

std::string solvers_usage() {
    return "Commands:\n"
           "  paintshop <solver> <instance.mix> [--option value ...]   run a solver, print one CSV row\n"
           "  paintshop header <solver>                               print the CSV header of a solver\n"
           "  paintshop verify <instance.mix> <solution.csv>          check a solution and print its cost\n"
           "\n"
           "Solvers and options (defaults in parentheses):\n"
           "  greedy-paper   Greedy and fill-rate greedy of Stappert et al. (Appendix J), best of a 101x101 grid\n"
           "  beam           Beam search with full lane symmetry\n"
           "                   --beta N (1000)  --guide frag|lb|none (frag)  --tr-weight W (0.4)\n"
           "                   --tie-break progress|key|generation|fill|cost-high|random:<seed> (fill)\n"
           "                   --run-cap K (0 = unlimited)  --solution-out FILE\n"
           "  epping         Rolling-horizon DP adapted from Epping (2004), full lane symmetry\n"
           "                   --window W (6)  --max-states M (50000)  --select cost|bound (cost)  --solution-out FILE\n"
           "  astar          Exact A* with the fragmentation bound (lanes of equal capacity)\n"
           "                   --ub UB (required)  --max-states-millions M (200)  --solution-out FILE\n";
}

std::vector<std::string> solver_columns(const std::string& name) {
    if (name == "greedy-paper") return PaperGreedySolver().columns();
    if (name == "beam") return BeamSearchSolver({}).columns();
    if (name == "epping") return EppingSolver({}).columns();
    if (name == "astar") return AStarSolver({}).columns();
    throw std::runtime_error("unknown solver: " + name);
}

std::unique_ptr<Solver> make_solver(const std::string& name, const Options& opt) {
    if (name == "greedy-paper") {
        opt.check_allowed({});
        return std::make_unique<PaperGreedySolver>();
    }
    if (name == "beam") {
        opt.check_allowed({"beta", "guide", "tr-weight", "tie-break", "run-cap", "solution-out"});
        BeamSearchParams p;
        p.beta = opt.get_int("beta", p.beta);
        p.guide = opt.get_string("guide", p.guide);
        p.tr_weight = opt.get_double("tr-weight", p.tr_weight);
        p.tie_break = opt.get_string("tie-break", p.tie_break);
        p.run_cap = opt.get_int("run-cap", p.run_cap);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        static const std::set<std::string> tie_breaks = {"progress", "key", "generation", "fill", "cost-high"};
        if (!tie_breaks.count(p.tie_break) && p.tie_break.rfind("random:", 0) != 0)
            throw std::runtime_error("beam: unknown --tie-break " + p.tie_break);
        if (p.guide != "frag" && p.guide != "lb" && p.guide != "none")
            throw std::runtime_error("beam: unknown guide " + p.guide);
        if (p.tr_weight < 0) throw std::runtime_error("beam: --tr-weight must be >= 0");
        return std::make_unique<BeamSearchSolver>(p);
    }
    if (name == "epping") {
        opt.check_allowed({"window", "max-states", "select", "solution-out"});
        EppingParams p;
        p.window = opt.get_int("window", p.window);
        p.max_states = opt.get_long("max-states", p.max_states);
        p.select = opt.get_string("select", p.select);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        if (p.select != "cost" && p.select != "bound") throw std::runtime_error("epping: --select must be cost or bound");
        return std::make_unique<EppingSolver>(p);
    }
    if (name == "astar") {
        opt.check_allowed({"ub", "max-states-millions", "solution-out"});
        AStarParams p;
        p.ub = opt.require_int("ub");
        p.max_states_millions = opt.get_long("max-states-millions", p.max_states_millions);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        return std::make_unique<AStarSolver>(p);
    }
    throw std::runtime_error("unknown solver: " + name);
}

}  // namespace paintshop
