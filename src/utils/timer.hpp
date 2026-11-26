#pragma once

#include <chrono>

namespace paintshop {

class Timer {
public:
    Timer() : t0_(std::chrono::steady_clock::now()) {}
    double elapsed() const { return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0_).count(); }

private:
    std::chrono::steady_clock::time_point t0_;
};

}  // namespace paintshop
