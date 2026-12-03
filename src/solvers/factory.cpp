#include "solvers/factory.hpp"

#include <set>
#include <stdexcept>

#include "solvers/astar.hpp"
#include "solvers/beam_search.hpp"
#include "solvers/epping.hpp"
#include "solvers/exact_bfs.hpp"
#include "solvers/greedy.hpp"
#include "solvers/lns.hpp"
#include "solvers/simulated_annealing.hpp"

namespace paintshop {

std::string solvers_usage() {
    return "Commands:\n"
           "  paintshop <solver> <instance.mix> [--option value ...]   run a solver, print one CSV row\n"
           "  paintshop header <solver>                               print the CSV header of a solver\n"
           "  paintshop verify <instance.mix> <solution.csv>          check a solution and print its cost\n"
           "\n"
           "Solvers and options:\n"
           "  greedy-paper   Greedy and fill-rate greedy of Stappert et al. (Appendix J), best of a 101x101 grid\n"
           "  greedy-fill    Our pilot fill-rate greedy, best of a 101x101 grid\n"
           "  beam           Beam search\n"
           "                   --beta N (1000)  --guide fragtr|frag|lbtr|lb|none (fragtr)\n"
           "                   --tr-weight W (default of the guide)\n"
           "                   --run-cap K (0 = unlimited)\n"
           "                   --tie-break progress|key|generation|fill|cost-high|random:<seed>\n"
           "                   --assignment-out FILE  --solution-out FILE  --stats-out FILE\n"
           "  lns            Large neighborhood search: beam search start, windows repaired by a narrow beam search\n"
           "                   start: --beta --guide --tr-weight --tie-break (as beam)\n"
           "                   --repair-width B (100)  --window-min K (20)  --window-max K (60)\n"
           "                   --repair-guide target|frag (target)  --repair-tr-weight W (that of the start)\n"
           "                   --repair-target cars|colors (cars)\n"
           "                   --accept equal|improving (equal)  --time-limit CPU-SEC (60)\n"
           "                   --max-iterations K (0 = CPU time)  --seed S (1)  --solution-out FILE\n"
           "  epping         Rolling-horizon DP adapted from Epping (2004)\n"
           "                   --window W (6)  --max-states M (50000)  --select cost|bound (cost)  --solution-out FILE\n"
           "  sa             Simulated annealing over lane assignments\n"
           "                   --time-limit CPU-SEC (60)  --decoder-width B (10)  --final-width B (5000)\n"
           "                   --t0 T (0.5)  --tf T (0.01)  --seed S (1)  --init-assignment FILE\n"
           "                   --max-iterations K (0 = CPU time)  --solution-out FILE\n"
           "  sa-check       Truncated vs exact decoder on random assignments   --samples N (100)\n"
           "  exact          Exact 0-1 uniform-cost search (2x2 buffers)      --no-greedy\n"
           "  astar          Exact A* with the fragmentation bound\n"
           "                   --ub UB (required)  --max-states-millions M (200)  --decoder full|A|B|C (full)\n";
}

std::vector<std::string> solver_columns(const std::string& name) {
    if (name == "greedy-paper") return PaperGreedySolver().columns();
    if (name == "greedy-fill") return FillRateGreedySolver().columns();
    if (name == "beam") return BeamSearchSolver({}).columns();
    if (name == "lns") return LnsSolver({}).columns();
    if (name == "epping") return EppingSolver({}).columns();
    if (name == "sa") return SimulatedAnnealingSolver({}).columns();
    if (name == "sa-check") return DecoderCheckSolver(0).columns();
    if (name == "exact") return ExactBfsSolver(false).columns();
    if (name == "astar") return AStarSolver({}).columns();
    throw std::runtime_error("unknown solver: " + name);
}

namespace {

// Options shared by the beam search and the initial beam search of the LNS.
BeamSearchParams beam_params(const Options& opt) {
    BeamSearchParams p;
    p.beta = opt.get_int("beta", p.beta);
    p.guide = opt.get_string("guide", p.guide);
    p.tr_weight = opt.get_double("tr-weight", p.tr_weight);
    p.tie_break = opt.get_string("tie-break", p.tie_break);
    static const std::set<std::string> tie_breaks = {"progress", "key", "generation", "fill", "cost-high"};
    if (!tie_breaks.count(p.tie_break) && p.tie_break.rfind("random:", 0) != 0)
        throw std::runtime_error("beam: unknown --tie-break " + p.tie_break);
    if (p.guide != "fragtr" && p.guide != "frag" && p.guide != "lbtr" && p.guide != "lb" && p.guide != "none")
        throw std::runtime_error("beam: unknown guide " + p.guide);
    return p;
}

}  // namespace

std::unique_ptr<Solver> make_solver(const std::string& name, const Options& opt) {
    if (name == "greedy-paper") {
        opt.check_allowed({});
        return std::make_unique<PaperGreedySolver>();
    }
    if (name == "greedy-fill") {
        opt.check_allowed({});
        return std::make_unique<FillRateGreedySolver>();
    }
    if (name == "beam") {
        opt.check_allowed({"beta", "guide", "tr-weight", "run-cap", "tie-break", "symmetry", "assignment-out",
                           "solution-out", "stats-out"});
        BeamSearchParams p = beam_params(opt);
        p.run_cap = opt.get_int("run-cap", p.run_cap);
        p.assignment_out = opt.get_string("assignment-out", p.assignment_out);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        p.stats_out = opt.get_string("stats-out", p.stats_out);
        p.symmetry = opt.get_string("symmetry", p.symmetry);
        if (p.symmetry != "local" && p.symmetry != "full")
            throw std::runtime_error("beam: --symmetry must be local or full");
        return std::make_unique<BeamSearchSolver>(p);
    }
    if (name == "lns") {
        opt.check_allowed({"beta", "guide", "tr-weight", "tie-break", "repair-width", "window-min", "window-max",
                           "repair-guide", "repair-tr-weight", "repair-target", "accept", "time-limit",
                           "max-iterations", "seed", "solution-out"});
        LnsParams p;
        p.start = beam_params(opt);
        p.repair_width = opt.get_int("repair-width", p.repair_width);
        p.window_min = opt.get_int("window-min", p.window_min);
        p.window_max = opt.get_int("window-max", p.window_max);
        p.repair_guide = opt.get_string("repair-guide", p.repair_guide);
        p.repair_tr_weight = opt.get_double("repair-tr-weight", p.repair_tr_weight);
        p.repair_target = opt.get_string("repair-target", p.repair_target);
        p.accept = opt.get_string("accept", p.accept);
        if (p.repair_target != "cars" && p.repair_target != "colors")
            throw std::runtime_error("lns: --repair-target must be cars or colors");
        if (p.accept != "equal" && p.accept != "improving")
            throw std::runtime_error("lns: --accept must be equal or improving");
        p.time_limit = opt.get_double("time-limit", p.time_limit);
        p.max_iterations = opt.get_long("max-iterations", p.max_iterations);
        p.seed = opt.get_int("seed", p.seed);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        if (p.repair_guide != "target" && p.repair_guide != "frag")
            throw std::runtime_error("lns: --repair-guide must be target or frag");
        if (p.window_min < 1 || p.window_max < p.window_min) throw std::runtime_error("lns: bad window");
        if (p.repair_width < 1) throw std::runtime_error("lns: bad repair width");
        return std::make_unique<LnsSolver>(p);
    }
    if (name == "epping") {
        opt.check_allowed({"window", "max-states", "select", "symmetry", "solution-out"});
        EppingParams p;
        p.window = opt.get_int("window", p.window);
        p.max_states = opt.get_long("max-states", p.max_states);
        p.select = opt.get_string("select", p.select);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        if (p.select != "cost" && p.select != "bound") throw std::runtime_error("epping: --select must be cost or bound");
        p.symmetry = opt.get_string("symmetry", p.symmetry);
        if (p.symmetry != "local" && p.symmetry != "full")
            throw std::runtime_error("epping: --symmetry must be local or full");
        return std::make_unique<EppingSolver>(p);
    }
    if (name == "sa") {
        opt.check_allowed({"time-limit", "decoder-width", "final-width", "t0", "tf", "seed", "init-assignment",
                           "max-iterations", "solution-out"});
        SimulatedAnnealingParams p;
        p.time_limit = opt.get_double("time-limit", p.time_limit);
        p.decoder_width = opt.get_int("decoder-width", p.decoder_width);
        p.final_width = opt.get_int("final-width", p.final_width);
        p.t0 = opt.get_double("t0", p.t0);
        p.tf = opt.get_double("tf", p.tf);
        p.seed = opt.get_int("seed", p.seed);
        p.init_assignment = opt.get_string("init-assignment", p.init_assignment);
        p.max_iterations = opt.get_long("max-iterations", p.max_iterations);
        p.solution_out = opt.get_string("solution-out", p.solution_out);
        return std::make_unique<SimulatedAnnealingSolver>(p);
    }
    if (name == "sa-check") {
        opt.check_allowed({"samples"});
        return std::make_unique<DecoderCheckSolver>(opt.get_int("samples", 100));
    }
    if (name == "exact") {
        opt.check_allowed({"no-greedy"});
        return std::make_unique<ExactBfsSolver>(opt.get_flag("no-greedy"));
    }
    if (name == "astar") {
        opt.check_allowed({"ub", "max-states-millions", "decoder"});
        AStarParams p;
        p.ub = opt.require_int("ub");
        p.max_states_millions = opt.get_long("max-states-millions", p.max_states_millions);
        p.decoder = opt.get_string("decoder", p.decoder);
        return std::make_unique<AStarSolver>(p);
    }
    throw std::runtime_error("unknown solver: " + name);
}

}  // namespace paintshop
