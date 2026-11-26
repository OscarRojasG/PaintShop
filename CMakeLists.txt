cmake_minimum_required(VERSION 3.16)
project(PaintShop LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_FLAGS_RELEASE "-O3")

# The reported results were obtained with -O3 -march=native. Floating-point contraction may change ties in the
# beam search ranking, so keep this ON to reproduce them exactly.
option(PAINTSHOP_NATIVE "Compile with -march=native" ON)
if(PAINTSHOP_NATIVE)
  add_compile_options(-march=native)
endif()

add_compile_options(-Wall -Wextra)

add_executable(paintshop
  src/main.cpp
  src/core/instance.cpp
  src/core/state.cpp
  src/core/verify.cpp
  src/core/bounds.cpp
  src/core/solution.cpp
  src/utils/options.cpp
  src/solvers/factory.cpp
  src/solvers/greedy.cpp
  src/solvers/beam_search.cpp
  src/solvers/lns.cpp
  src/solvers/epping.cpp
  src/solvers/lane_assignment_decoder.cpp
  src/solvers/simulated_annealing.cpp
  src/solvers/exact_bfs.cpp
  src/solvers/astar.cpp
)
target_include_directories(paintshop PRIVATE src)

# Regression test against the stored results (python tests/regression.py); run with `ctest --test-dir build`.
enable_testing()
find_package(Python3 COMPONENTS Interpreter)
if(Python3_FOUND)
  add_test(NAME regression COMMAND ${Python3_EXECUTABLE} ${CMAKE_SOURCE_DIR}/tests/regression.py)
  set_tests_properties(regression PROPERTIES WORKING_DIRECTORY ${CMAKE_SOURCE_DIR})
endif()
