#ifndef BENCHMARK_ALL_SOLVER_FRONTIER_MODERN_BORUVKA_HPP
#define BENCHMARK_ALL_SOLVER_FRONTIER_MODERN_BORUVKA_HPP

#include "../../kkt/experimental_multigraph_contraction.hpp"

#include <utility>
#include <vector>

namespace benchmark_frontier {

// Keep separate controls: composing maps or fusing rounds need not improve
// every input. No graph-family dispatch or timing-dependent policy is used.
enum class RetainedKernel {
    packed,
    composed,
    fused
};

// Repeated retained-edge Boruvka, using the same contraction implementations
// available to the selected KKT. Return the selected original IDs directly;
// there is no output hash table, sorting, heavy-edge filtering, or sampling.
//
// The input contract matches kkt_edge_ids: loop-free undirected graphs,
// distinct costs, unique original IDs, valid endpoints and representable
// internal int indices. Disconnected graphs, isolates and parallel edges are
// supported; IDs may be sparse or negative. Result order is unspecified.
// Input validity is a caller obligation, not checked by this wrapper.
//
// This function owns its problem. Pass problem(n, tuples) directly, or move
// an already prepared problem. Passing an lvalue intentionally copies its
// edge vector; a timing harness must state whether that copy is included.
// Quotients replace their predecessors, releasing prior input storage.
inline std::vector<int> modern_boruvka(problem input, RetainedKernel kernel)
{
    std::vector<int> selected_ids;
    while (!input.graph_edges.empty()) {
        if (kernel == RetainedKernel::fused) {
            auto contracted =
                kkt_experiment::retain_parallel_two_steps_compose_quotient_map(input);
            selected_ids.insert(selected_ids.end(),
                                contracted.edges1.begin(), contracted.edges1.end());
            // This is the same early-termination condition as selected KKT.
            // The shared helper handles both a single resulting component and
            // a disconnected collection whose first quotient has no edges.
            if (!contracted.second_started) break;
            selected_ids.insert(selected_ids.end(),
                                contracted.edges2.begin(), contracted.edges2.end());
            input = std::move(contracted.reduced);
        } else {
            auto contracted = kernel == RetainedKernel::packed
                ? kkt_experiment::retain_parallel_step_policy<true>(input)
                : kkt_experiment::retain_parallel_step_compose_quotient_map(input);
            selected_ids.insert(selected_ids.end(),
                                contracted.first.begin(), contracted.first.end());
            input = std::move(contracted.second);
        }
    }
    return selected_ids;
}

// Convenience API for the primary fused versus unfused comparison. Both
// choices use packed minima and composed quotient maps. The enum overload
// additionally exposes the packed-only control without changing this API.
inline std::vector<int> modern_boruvka(problem input, bool fuse)
{
    return modern_boruvka(std::move(input),
                         fuse ? RetainedKernel::fused : RetainedKernel::composed);
}

}  // namespace benchmark_frontier

#endif
