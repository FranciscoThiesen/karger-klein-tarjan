#include "kernel.hpp"
namespace contraction_replay {
// Selected production degree-loop body; only the contiguous edge range adapter differs.
// Preconditions are validated outside timing. Both modes call this single function.
__attribute__((noinline)) std::size_t degree_pass(const Edge* edges,std::size_t total_edges,
                                                const int* super_node_id,int* super_node_degree) {
    std::size_t crossing_edges = 0;
    for (std::size_t i = 0; i < total_edges; ++i) {
        const Edge& edge = edges[i];
        const int from = super_node_id[edge.from];
        const int to = super_node_id[edge.to];
        if (from != to) {
            ++super_node_degree[from];
            ++super_node_degree[to];
            ++crossing_edges;
        }
    }
    return crossing_edges;
}
}
