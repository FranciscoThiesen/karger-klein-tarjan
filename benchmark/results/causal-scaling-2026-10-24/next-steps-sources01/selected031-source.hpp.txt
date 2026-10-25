#ifndef KKT_EXPERIMENTAL_MULTIGRAPH_CONTRACTION_HPP
#define KKT_EXPERIMENTAL_MULTIGRAPH_CONTRACTION_HPP

// Opt-in experiment, not a replacement for the public simple-quotient step.
// Keep every crossing edge after contracting the selected forest. The KKT
// sampling/filtering recursion accepts parallel edges; repeated Boruvka's
// public step continues to deduplicate them. Input order is preserved here,
// so enabling this experiment changes subsequent random sampling trajectories.
#include "kkt.hpp"
#include "../common/phase_stats.hpp"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <limits>
#include <type_traits>
#include <utility>
#include <vector>

namespace kkt_experiment {

namespace retained_detail {

// Valid positions are [0, INT_MAX). Signed-cost order followed by position
// order preserves the first edge of every equal-cost tie. Widen before shift.
inline constexpr std::uint64_t minimum_key(int cost, int position) noexcept
{
    static_assert(std::numeric_limits<int>::digits == 31,
                  "packed minimum requires signed 32-bit int");
    return (std::uint64_t(std::uint32_t(cost) ^ UINT32_C(0x80000000)) << 32)
        | std::uint32_t(position);
}

inline constexpr int minimum_index(std::uint64_t key) noexcept
{
    return key == UINT64_MAX ? -1 : static_cast<int>(std::uint32_t(key));
}

}  // namespace retained_detail

// Every translation unit sees both policies and the same definitions. Only
// the KKT caller opts into Packed; the existing shared wrapper stays false.
template <bool Packed>
inline std::pair<std::vector<int>, problem> retain_parallel_step_policy(const problem& P)
{
    KKT_PHASE(contraction);
    const int n = P.num_vertices;
    if constexpr (Packed) {
        assert(P.graph_edges.size() <= static_cast<std::size_t>(std::numeric_limits<int>::max()));
    }
    const int total_edges = static_cast<int>(P.graph_edges.size());
    using Minimum = std::conditional_t<Packed, std::uint64_t, int>;
    constexpr Minimum absent = []() constexpr -> Minimum {
        if constexpr (Packed) return UINT64_MAX;
        else return -1;
    }();
    std::vector<Minimum> minimum(n, absent);
    const auto edge_index = [&](int vertex) {
        if constexpr (Packed) return retained_detail::minimum_index(minimum[vertex]);
        else return minimum[vertex];
    };
    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, n);
    KKT_WORK_ADD(contraction_edges, total_edges);
    // n logical slots in both policies; packed minimum state occupies 8n
    // bytes instead of 4n on the supported ABI. This is not byte accounting.
    KKT_WORK_ADD(initialized_slots, n);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    {
    KKT_PHASE(minimum_scan);
    for (int i = 0; i < total_edges; ++i) {
        const Edge& edge = P.graph_edges[i];
        if constexpr (Packed) {
            const std::uint64_t key = retained_detail::minimum_key(edge.cost, i);
            if (key < minimum[edge.from]) minimum[edge.from] = key;
            if (key < minimum[edge.to]) minimum[edge.to] = key;
        } else {
            if (minimum[edge.from] == -1 ||
                edge.cost < P.graph_edges[minimum[edge.from]].cost) {
                minimum[edge.from] = i;
            }
            if (minimum[edge.to] == -1 ||
                edge.cost < P.graph_edges[minimum[edge.to]].cost) {
                minimum[edge.to] = i;
            }
        }
    }
    }

    std::vector<int> selected_edges;
    selected_edges.reserve(std::min(n, total_edges));
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int selected_index = edge_index(vertex);
        if (selected_index == -1) continue;
        const Edge& edge = P.graph_edges[selected_index];
        const int other = edge.from == vertex ? edge.to : edge.from;
        if (vertex <= other || edge_index(other) != selected_index) {
            selected_edges.push_back(edge.id);
        }
    }

    // Identical selection and component numbering to boruvka_step. A selected
    // edge's endpoints belong to one component, so it cannot remain below.
    const int unassigned = -n - 1;
    std::vector<int> super_node_id(n, unassigned);
    KKT_WORK_ADD(initialized_slots, n);
    const auto successor = [&](int vertex) {
        const Edge& edge = P.graph_edges[edge_index(vertex)];
        return edge.from == vertex ? edge.to : edge.from;
    };
    int next_component_id = 0;
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int start = 0; start < n; ++start) {
        if (super_node_id[start] != unassigned) continue;
        if (edge_index(start) == -1) {
            super_node_id[start] = next_component_id++;
            continue;
        }
        const int marker = -start - 1;
        int vertex = start;
        while (super_node_id[vertex] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = marker;
            vertex = successor(vertex);
        }
        assert(super_node_id[vertex] >= 0 || super_node_id[vertex] == marker);
        const int component = super_node_id[vertex] >= 0
            ? super_node_id[vertex] : next_component_id++;
        vertex = start;
        while (super_node_id[vertex] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = component;
            vertex = successor(vertex);
        }
    }
    if (next_component_id <= 1) {
        return {std::move(selected_edges), problem(0, std::vector<Edge>{}, P.max_edge_id)};
    }

    std::vector<int> super_node_degree(next_component_id, 0);
    KKT_WORK_ADD(initialized_slots, next_component_id);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    std::size_t crossing_edges = 0;
    for (const Edge& edge : P.graph_edges) {
        const int from = super_node_id[edge.from];
        const int to = super_node_id[edge.to];
        if (from != to) {
            ++super_node_degree[from];
            ++super_node_degree[to];
            ++crossing_edges;
        }
    }

    std::vector<int> super_node_new_id(next_component_id, 0);
    KKT_WORK_ADD(initialized_slots, next_component_id);
    KKT_WORK_ADD(contraction_vertex_visits, next_component_id);
    int next_non_isolated_id = 0;
    for (int component = 0; component < next_component_id; ++component) {
        if (super_node_degree[component] > 0) {
            super_node_new_id[component] = next_non_isolated_id++;
        }
    }

    // There can be more crossing edges than pairs of quotient vertices.
    // Reserve the exact count from the degree pass, not the simple-graph bound.
    std::vector<Edge> remaining_edges;
    remaining_edges.reserve(crossing_edges);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (const Edge& edge : P.graph_edges) {
        const int first = super_node_id[edge.from];
        const int second = super_node_id[edge.to];
        if (first == second) continue;
        const int from = super_node_new_id[first];
        const int to = super_node_new_id[second];
        remaining_edges.emplace_back(std::min(from, to), std::max(from, to),
                                     edge.cost, edge.id);
        KKT_WORK_ADD(edge_materializations, 1);
    }
    KKT_WORK_ADD(contraction_output_vertices, next_non_isolated_id);
    KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
    return {std::move(selected_edges),
            problem(next_non_isolated_id, std::move(remaining_edges), P.max_edge_id)};
}

// Separate experimental body preserves the accepted packed policy as a control.
// Compose vertex-to-component and component-to-compact maps once per vertex.
inline std::pair<std::vector<int>, problem> retain_parallel_step_compose_quotient_map(const problem& P)
{
    KKT_PHASE(contraction);
    const int n = P.num_vertices;
    assert(P.graph_edges.size() <= static_cast<std::size_t>(std::numeric_limits<int>::max()));
    const int total_edges = static_cast<int>(P.graph_edges.size());
    std::vector<std::uint64_t> minimum(n, UINT64_MAX);
    const auto edge_index = [&](int vertex) {
        return retained_detail::minimum_index(minimum[vertex]);
    };
    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, n);
    KKT_WORK_ADD(contraction_edges, total_edges);
    // Same one logical slot and eight payload bytes per vertex as packed.
    KKT_WORK_ADD(initialized_slots, n);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    {
    KKT_PHASE(minimum_scan);
    for (int i = 0; i < total_edges; ++i) {
        const Edge& edge = P.graph_edges[i];
        const std::uint64_t key = retained_detail::minimum_key(edge.cost, i);
        if (key < minimum[edge.from]) minimum[edge.from] = key;
        if (key < minimum[edge.to]) minimum[edge.to] = key;
    }
    }

    std::vector<int> selected_edges;
    selected_edges.reserve(std::min(n, total_edges));
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int selected_index = edge_index(vertex);
        if (selected_index == -1) continue;
        const Edge& edge = P.graph_edges[selected_index];
        const int other = edge.from == vertex ? edge.to : edge.from;
        if (vertex <= other || edge_index(other) != selected_index) {
            selected_edges.push_back(edge.id);
        }
    }

    // Identical selection and component numbering to boruvka_step. A selected
    // edge's endpoints belong to one component, so it cannot remain below.
    const int unassigned = -n - 1;
    std::vector<int> super_node_id(n, unassigned);
    KKT_WORK_ADD(initialized_slots, n);
    const auto successor = [&](int vertex) {
        const Edge& edge = P.graph_edges[edge_index(vertex)];
        return edge.from == vertex ? edge.to : edge.from;
    };
    int next_component_id = 0;
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int start = 0; start < n; ++start) {
        if (super_node_id[start] != unassigned) continue;
        if (edge_index(start) == -1) {
            super_node_id[start] = next_component_id++;
            continue;
        }
        const int marker = -start - 1;
        int vertex = start;
        while (super_node_id[vertex] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = marker;
            vertex = successor(vertex);
        }
        assert(super_node_id[vertex] >= 0 || super_node_id[vertex] == marker);
        const int component = super_node_id[vertex] >= 0
            ? super_node_id[vertex] : next_component_id++;
        vertex = start;
        while (super_node_id[vertex] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = component;
            vertex = successor(vertex);
        }
    }
    if (next_component_id <= 1) {
        return {std::move(selected_edges), problem(0, std::vector<Edge>{}, P.max_edge_id)};
    }

    std::vector<int> super_node_degree(next_component_id, 0);
    KKT_WORK_ADD(initialized_slots, next_component_id);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    std::size_t crossing_edges = 0;
    for (const Edge& edge : P.graph_edges) {
        const int from = super_node_id[edge.from];
        const int to = super_node_id[edge.to];
        if (from != to) {
            ++super_node_degree[from];
            ++super_node_degree[to];
            ++crossing_edges;
        }
    }

    std::vector<int> super_node_new_id(next_component_id, 0);
    KKT_WORK_ADD(initialized_slots, next_component_id);
    KKT_WORK_ADD(contraction_vertex_visits, next_component_id);
    int next_non_isolated_id = 0;
    for (int component = 0; component < next_component_id; ++component) {
        if (super_node_degree[component] > 0) {
            super_node_new_id[component] = next_non_isolated_id++;
        }
    }

    // There can be more crossing edges than pairs of quotient vertices.
    // Reserve the exact count from the degree pass, not the simple-graph bound.
    std::vector<Edge> remaining_edges;
    remaining_edges.reserve(crossing_edges);
    // After this pass, the array maps vertices directly to compact IDs.
    // An inactive component may share zero with active component zero: no
    // crossing edge touches an inactive component, so the output test is exact.
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        super_node_id[vertex] = super_node_new_id[super_node_id[vertex]];
    }
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (const Edge& edge : P.graph_edges) {
        const int from = super_node_id[edge.from];
        const int to = super_node_id[edge.to];
        if (from == to) continue;
        remaining_edges.emplace_back(std::min(from, to), std::max(from, to),
                                     edge.cost, edge.id);
        KKT_WORK_ADD(edge_materializations, 1);
    }
    KKT_WORK_ADD(contraction_output_vertices, next_non_isolated_id);
    KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
    return {std::move(selected_edges),
            problem(next_non_isolated_id, std::move(remaining_edges), P.max_edge_id)};
}

inline std::pair<std::vector<int>, problem> retain_parallel_step(const problem& P)
{
    return retain_parallel_step_policy<false>(P);
}

}  // namespace kkt_experiment

#endif
