#ifndef KKT_EXPERIMENTAL_VERTEX_LAYOUT_HPP
#define KKT_EXPERIMENTAL_VERTEX_LAYOUT_HPP

// Opt-in top-level representation experiment. This is not a default solver
// policy: counting and copying can outweigh any subsequent locality benefit.
#include "kkt.hpp"

#include <cstddef>
#include <cstdint>
#include <vector>

namespace kkt_experiment {

// Stable hot/cold partition by degree >= ceil(2m/n). The caller's graph, edge
// order, IDs and costs are preserved. Each endpoint is renamed bijectively.
// Domain: the same valid endpoints and signed-int sizes required by KKT.
// Work: O(n+m); storage: O(n+m), including the returned edge copy. Neither
// sorting nor hashing nor knowledge of the graph generator is used.
inline problem pack_vertices_by_degree(const problem& input)
{
    const int n = input.num_vertices;
    if (n == 0) return input;
    std::vector<std::uint64_t> degree(static_cast<std::size_t>(n), 0);
    for (const Edge& edge : input.graph_edges) {
        ++degree[edge.from];
        ++degree[edge.to];
    }
    const std::uint64_t endpoints = 2ULL * input.graph_edges.size();
    const std::uint64_t threshold = endpoints / static_cast<unsigned int>(n)
        + (endpoints % static_cast<unsigned int>(n) != 0);
    int hot_count = 0;
    for (auto value : degree) hot_count += value >= threshold;
    std::vector<int> new_id(static_cast<std::size_t>(n));
    int next_hot = 0, next_cold = hot_count;
    for (int vertex = 0; vertex < n; ++vertex) {
        new_id[vertex] = degree[vertex] >= threshold ? next_hot++ : next_cold++;
    }
    std::vector<Edge> edges;
    edges.reserve(input.graph_edges.size());
    for (const Edge& edge : input.graph_edges) {
        edges.emplace_back(new_id[edge.from], new_id[edge.to], edge.cost, edge.id);
    }
    return problem(n, std::move(edges), input.max_edge_id);
}

} // namespace kkt_experiment

#endif
