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

// Two logical rounds, one materialized quotient. The first quotient exists
// only as the stable subsequence of original records crossing first components.
// All translation units see this same definition; only the KKT caller opts in.
struct retained_two_step_result {
    std::vector<int> edges1;
    std::vector<int> edges2;
    problem reduced;
    bool second_started;
};

inline retained_two_step_result retain_parallel_two_steps_compose_quotient_map(const problem& P)
{
    KKT_PHASE(contraction);
    const int n = P.num_vertices;
    assert(P.graph_edges.size() <= static_cast<std::size_t>(std::numeric_limits<int>::max()));
    const int total_edges = static_cast<int>(P.graph_edges.size());
    std::vector<int> edges1;
    std::vector<int> first_component;
    int first_component_count = 0;
    {
    // End the first minimum buffer's lifetime before allocating second state.
    std::vector<std::uint64_t> minimum(n, UINT64_MAX);
    const auto edge_index = [&](int vertex) {
        return retained_detail::minimum_index(minimum[vertex]);
    };
    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, n);
    KKT_WORK_ADD(contraction_edges, total_edges);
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

    edges1.reserve(std::min(n, total_edges));
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int selected_index = edge_index(vertex);
        if (selected_index == -1) continue;
        const Edge& edge = P.graph_edges[selected_index];
        const int other = edge.from == vertex ? edge.to : edge.from;
        if (vertex <= other || edge_index(other) != selected_index) {
            edges1.push_back(edge.id);
        }
    }

    const int unassigned = -n - 1;
    first_component.assign(n, unassigned);
    KKT_WORK_ADD(initialized_slots, n);
    const auto successor = [&](int vertex) {
        const Edge& edge = P.graph_edges[edge_index(vertex)];
        return edge.from == vertex ? edge.to : edge.from;
    };
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int start = 0; start < n; ++start) {
        if (first_component[start] != unassigned) continue;
        if (edge_index(start) == -1) {
            first_component[start] = first_component_count++;
            continue;
        }
        const int marker = -start - 1;
        int vertex = start;
        while (first_component[vertex] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            first_component[vertex] = marker;
            vertex = successor(vertex);
        }
        assert(first_component[vertex] >= 0 || first_component[vertex] == marker);
        const int component = first_component[vertex] >= 0
            ? first_component[vertex] : first_component_count++;
        vertex = start;
        while (first_component[vertex] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            first_component[vertex] = component;
            vertex = successor(vertex);
        }
    }
    }
    if (first_component_count <= 1) {
        return {std::move(edges1), {}, problem(0, std::vector<Edge>{}, P.max_edge_id), false};
    }

    // A packed second key stores an ORIGINAL position. Its order agrees with
    // the stable first quotient's position order, without materializing it.
    std::vector<std::uint64_t> minimum2(first_component_count, UINT64_MAX);
    KKT_WORK_ADD(initialized_slots, first_component_count);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    std::size_t first_crossing_edges = 0;
    int first_active_count = 0;
    {
    KKT_PHASE(minimum_scan);
    for (int i = 0; i < total_edges; ++i) {
        const Edge& edge = P.graph_edges[i];
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        if (from == to) continue;
        ++first_crossing_edges;
        const std::uint64_t key = retained_detail::minimum_key(edge.cost, i);
        if (minimum2[from] == UINT64_MAX) ++first_active_count;
        if (minimum2[to] == UINT64_MAX) ++first_active_count;
        if (key < minimum2[from]) minimum2[from] = key;
        if (key < minimum2[to]) minimum2[to] = key;
    }
    }
    // Volume summaries retain the exact logical first quotient, while visits
    // and materializations below count the actual fused scans and writes.
    KKT_WORK_ADD(contraction_output_vertices, first_active_count);
    KKT_WORK_ADD(contraction_output_edges, first_crossing_edges);
    if (first_crossing_edges == 0) {
        return {std::move(edges1), {}, problem(0, std::vector<Edge>{}, P.max_edge_id), false};
    }

    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, first_active_count);
    KKT_WORK_ADD(contraction_edges, first_crossing_edges);
    const auto second_edge_index = [&](int component) {
        return retained_detail::minimum_index(minimum2[component]);
    };
    std::vector<int> edges2;
    edges2.reserve(std::min(static_cast<std::size_t>(first_active_count), first_crossing_edges));
    KKT_WORK_ADD(contraction_vertex_visits, first_component_count);
    for (int component = 0; component < first_component_count; ++component) {
        const int selected_index = second_edge_index(component);
        if (selected_index == -1) continue;
        const Edge& edge = P.graph_edges[selected_index];
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        const int other = from == component ? to : from;
        if (component <= other || second_edge_index(other) != selected_index) {
            edges2.push_back(edge.id);
        }
    }

    const int unassigned = -first_component_count - 1;
    std::vector<int> second_component(first_component_count, unassigned);
    KKT_WORK_ADD(initialized_slots, first_component_count);
    const auto second_successor = [&](int component) {
        const Edge& edge = P.graph_edges[second_edge_index(component)];
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        return from == component ? to : from;
    };
    int second_component_count = 0;
    KKT_WORK_ADD(contraction_vertex_visits, first_component_count);
    for (int start = 0; start < first_component_count; ++start) {
        // Inactive first components do not exist in the ordinary quotient.
        if (second_edge_index(start) == -1 || second_component[start] != unassigned) continue;
        const int marker = -start - 1;
        int component = start;
        while (second_component[component] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            second_component[component] = marker;
            component = second_successor(component);
        }
        assert(second_component[component] >= 0 || second_component[component] == marker);
        const int assigned = second_component[component] >= 0
            ? second_component[component] : second_component_count++;
        component = start;
        while (second_component[component] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            second_component[component] = assigned;
            component = second_successor(component);
        }
    }
    if (second_component_count <= 1) {
        return {std::move(edges1), std::move(edges2),
                problem(0, std::vector<Edge>{}, P.max_edge_id), true};
    }

    std::vector<int> degree2(second_component_count, 0);
    KKT_WORK_ADD(initialized_slots, second_component_count);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    std::size_t second_crossing_edges = 0;
    for (const Edge& edge : P.graph_edges) {
        const int first = first_component[edge.from];
        const int second = first_component[edge.to];
        // This test must precede access to the unassigned inactive entries.
        if (first == second) continue;
        const int from = second_component[first];
        const int to = second_component[second];
        if (from != to) {
            ++degree2[from];
            ++degree2[to];
            ++second_crossing_edges;
        }
    }

    std::vector<int> compact2(second_component_count, -1);
    KKT_WORK_ADD(initialized_slots, second_component_count);
    KKT_WORK_ADD(contraction_vertex_visits, second_component_count);
    int final_vertex_count = 0;
    for (int component = 0; component < second_component_count; ++component) {
        if (degree2[component] > 0) compact2[component] = final_vertex_count++;
    }

    std::vector<Edge> remaining_edges;
    remaining_edges.reserve(second_crossing_edges);
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int first = first_component[vertex];
        first_component[vertex] = second_edge_index(first) == -1
            ? -1 : compact2[second_component[first]];
    }
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (const Edge& edge : P.graph_edges) {
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        if (from == to) continue;
        // An inactive final component has no edge to a different component.
        assert(from >= 0 && from < final_vertex_count);
        assert(to >= 0 && to < final_vertex_count);
        remaining_edges.emplace_back(std::min(from, to), std::max(from, to),
                                     edge.cost, edge.id);
        KKT_WORK_ADD(edge_materializations, 1);
    }
    KKT_WORK_ADD(contraction_output_vertices, final_vertex_count);
    KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
    return {std::move(edges1), std::move(edges2),
            problem(final_vertex_count, std::move(remaining_edges), P.max_edge_id), true};
}

inline std::pair<std::vector<int>, problem> retain_parallel_step(const problem& P)
{
    return retain_parallel_step_policy<false>(P);
}

}  // namespace kkt_experiment

#endif
