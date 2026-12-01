#ifndef BENCHMARK_EXTERNAL_BASELINES_HPP
#define BENCHMARK_EXTERNAL_BASELINES_HPP

// Third-party minimum spanning forest codes, built sequentially and called
// through their own input types. Inputs are converted ahead of time so that
// only the library's algorithm is timed. Both libraries store weights as
// 32-bit floats: use integer weights below 2^24 so they solve the same
// instance as everyone else. See fetch.sh for sources and revisions.

#include "common/edge.hpp"

#include <cstddef>
#include <vector>

namespace external_baselines {

struct PbbsInput;
PbbsInput* pbbs_prepare(int n, const Edge* edges, std::size_t m);
std::vector<int> pbbs_serial_mst(PbbsInput* input);  // PBBS bench/serialMST.C, unmodified
void pbbs_release(PbbsInput* input);

struct ParlayInput;
ParlayInput* parlay_prepare(int n, const Edge* edges, std::size_t m);
std::vector<int> parlay_filter_kruskal(ParlayInput* input);  // ParlayLib examples/filter_kruskal.h
void parlay_release(ParlayInput* input);

}  // namespace external_baselines

#endif
