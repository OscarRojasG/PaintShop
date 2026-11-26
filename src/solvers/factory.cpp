#include "solvers/factory.hpp"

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
    return "Solvers and options:\n"
           "  greedy-paper   Greedy and fill-rate greedy of Stappert et al. (Appendix J), best of a 101x101 grid\n"
           "  greedy-fill    Our pilot fill-rate greedy, best of a 101x101 grid\n"
           "  beam           Beam search\n"
           "                   --beta N (1000)  --guide fragtr|frag|lbtr|lb|none (fragtr)\n"
           "                   --run-cap K (0 = unlimited)  --assignment-out FILE\n"
           "  lns            Large neighborhood search: beam search start, windows repaired by a beam search\n"
           "                   --beta N (1000)  --repair-width B (200)  --window-min K (10)  --window-max K (40)\n"
           "                   --time-limit SEC (60)  --max-iterations K (0 = wall clock)  --seed S (1)\n"
           "                   --repair-guide target|frag (target)\n"
           "  epping         Rolling-horizon DP adapted from Epping (2004)\n"
           "                   --window W (6)  --max-states M (50000)  --select cost|bound (cost)\n"
           "  sa             Simulated annealing over lane assignments\n"
           "                   --time-limit SEC (60)  --decoder-width B (10)  --final-width B (5000)\n"
           "                   --t0 T (0.5)  --tf T (0.01)  --seed S (1)  --init-assignment FILE\n"
           "                   --max-iterations K (0 = wall clock)\n"
           "  sa-check       Truncated vs exact decoder on random assignments   --samples N (100)\n"
           "  exact          Exact 0-1 uniform-cost search (2x2 buffers)      --no-greedy\n"
           "  astar          Exact A* with the fragmentation bound\n"
           "                   --ub UB (required)  --max-states-millions M (200)  --decoder full|A|B|C (full)\n";
}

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
        opt.check_allowed({"beta", "guide", "run-cap", "assignment-out"});
        BeamSearchParams p;
        p.beta = opt.get_int("beta", p.beta);
        p.guide = opt.get_string("guide", p.guide);
        p.run_cap = opt.get_int("run-cap", p.run_cap);
        p.assignment_out = opt.get_string("assignment-out", p.assignment_out);
        if (p.guide != "fragtr" && p.guide != "frag" && p.guide != "lbtr" && p.guide != "lb" && p.guide != "none")
            throw std::runtime_error("beam: unknown guide " + p.guide);
        return std::make_unique<BeamSearchSolver>(p);
    }
    if (name == "lns") {
        opt.check_allowed({"beta", "repair-width", "window-min", "window-max", "time-limit", "max-iterations", "seed",
                           "repair-guide"});
        LnsParams p;
        p.beta = opt.get_int("beta", p.beta);
        p.repair_width = opt.get_int("repair-width", p.repair_width);
        p.window_min = opt.get_int("window-min", p.window_min);
        p.window_max = opt.get_int("window-max", p.window_max);
        p.time_limit = opt.get_double("time-limit", p.time_limit);
        p.max_iterations = opt.get_long("max-iterations", p.max_iterations);
        p.seed = opt.get_int("seed", p.seed);
        p.repair_guide = opt.get_string("repair-guide", p.repair_guide);
        if (p.repair_guide != "target" && p.repair_guide != "frag")
            throw std::runtime_error("lns: --repair-guide must be target or frag");
        if (p.window_min < 1 || p.window_max < p.window_min) throw std::runtime_error("lns: bad window");
        return std::make_unique<LnsSolver>(p);
    }
    if (name == "epping") {
        opt.check_allowed({"window", "max-states", "select"});
        EppingParams p;
        p.window = opt.get_int("window", p.window);
        p.max_states = opt.get_long("max-states", p.max_states);
        p.select = opt.get_string("select", p.select);
        if (p.select != "cost" && p.select != "bound") throw std::runtime_error("epping: --select must be cost or bound");
        return std::make_unique<EppingSolver>(p);
    }
    if (name == "sa") {
        opt.check_allowed({"time-limit", "decoder-width", "final-width", "t0", "tf", "seed", "init-assignment",
                           "max-iterations"});
        SimulatedAnnealingParams p;
        p.time_limit = opt.get_double("time-limit", p.time_limit);
        p.decoder_width = opt.get_int("decoder-width", p.decoder_width);
        p.final_width = opt.get_int("final-width", p.final_width);
        p.t0 = opt.get_double("t0", p.t0);
        p.tf = opt.get_double("tf", p.tf);
        p.seed = opt.get_int("seed", p.seed);
        p.init_assignment = opt.get_string("init-assignment", p.init_assignment);
        p.max_iterations = opt.get_long("max-iterations", p.max_iterations);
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
