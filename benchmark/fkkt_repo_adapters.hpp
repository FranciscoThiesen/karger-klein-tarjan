#ifndef BENCHMARK_FKKT_REPO_ADAPTERS_HPP
#define BENCHMARK_FKKT_REPO_ADAPTERS_HPP

// The repository's original solvers behind one signature, for fkkt_bench.
// Each call times exactly what benchmark/diverse_benchmark.cpp times: the
// public function on the tuple edge list (for KKT, including construction of
// its `problem`), excluding conversion of the result to edge ids.

#include <tuple>
#include <vector>

namespace repo_adapters {

using TupleGraph = std::vector<std::tuple<int, int, int, int>>;

// Each returns the elapsed seconds and stores the chosen edge ids.
double kkt(const TupleGraph& graph, int n, unsigned int seed, std::vector<int>& ids);
double kruskal(const TupleGraph& graph, int n, std::vector<int>& ids);
double prim(const TupleGraph& graph, int n, std::vector<int>& ids);
double boruvka(const TupleGraph& graph, int n, std::vector<int>& ids);

}  // namespace repo_adapters

#endif
