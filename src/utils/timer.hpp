#pragma once

#include <ctime>

namespace paintshop {

// Measures the CPU time of the process since its construction (clock_gettime with CLOCK_PROCESS_CPUTIME_ID: user +
// system time of all the threads of the process). It is the only clock used: for the reported times and for the
// time limit of the simulated annealing. The solvers are single-threaded, so it is the time spent computing, and it
// does not count the time the process is paused by the operating system.
class Timer {
public:
    Timer() : t0_(now()) {}
    double elapsed() const { return now() - t0_; }  // CPU seconds

private:
    static double now() {
        timespec ts;
        clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts);
        return ts.tv_sec + ts.tv_nsec * 1e-9;
    }
    double t0_;
};

}  // namespace paintshop
