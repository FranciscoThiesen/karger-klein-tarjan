#ifndef KKT_EXPERIMENTAL_NARROW_CONTRACTION_HPP
#define KKT_EXPERIMENTAL_NARROW_CONTRACTION_HPP

// Opt-in exact-representation experiment. The original fused contraction stays
// unchanged. This copy narrows only finalized labels; signed successor markers
// retain int storage. No vertex/edge reordering or random-stream change is made.
#include "experimental_multigraph_contraction.hpp"
#include <type_traits>

namespace kkt_experiment {
namespace narrow_detail {

struct MapWidthStats {
    std::uint64_t narrow_calls = 0;
    std::uint64_t wide_calls = 0;
    std::uint64_t converted_vertices = 0;
    std::uint64_t largest_narrow_first_components = 0;
};
#ifdef KKT_MAP_WIDTH_STATS
inline thread_local MapWidthStats* active = nullptr;
class ScopedMapWidthStats {
    MapWidthStats* previous;
public:
    explicit ScopedMapWidthStats(MapWidthStats& value) : previous(active) { active = &value; }
    ~ScopedMapWidthStats() { active = previous; }
    ScopedMapWidthStats(const ScopedMapWidthStats&) = delete;
    ScopedMapWidthStats& operator=(const ScopedMapWidthStats&) = delete;
};
#endif
inline void record_dispatch(bool narrow, int vertices, int components) {
#ifdef KKT_MAP_WIDTH_STATS
    if (!active) return;
    if (narrow) {
        ++active->narrow_calls;
        active->converted_vertices += static_cast<std::uint64_t>(vertices);
        active->largest_narrow_first_components = std::max(
            active->largest_narrow_first_components, static_cast<std::uint64_t>(components));
    } else ++active->wide_calls;
#else
    (void)narrow; (void)vertices; (void)components;
#endif
}

// Same second-round operations and ordering as the original fused helper.
// Component is int or uint16_t, selected once outside all edge scans.
template<class Component>
inline retained_two_step_result finish(const problem& P, std::vector<int> edges1,
                                      std::vector<Component> first_component,
                                      int first_component_count)
{
    const int n = P.num_vertices;
    const int total_edges = static_cast<int>(P.graph_edges.size());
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
    // Before composition, every value is a valid first-component ID, including
    // 65535 when there are exactly 65536 components. After composition, active
    // second components contain at least two active first components, so at most
    // 32768 remain. Only now is 65535 available as the narrow inactive sentinel.
    if constexpr (std::is_same<Component, std::uint16_t>::value) {
        assert(first_component_count <= 65536);
        assert(final_vertex_count <= 32768);
    }
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int first = first_component[vertex];
        // Conversion of -1 to uint16_t is defined modulo 65536.
        first_component[vertex] = static_cast<Component>(second_edge_index(first) == -1
            ? -1 : compact2[second_component[first]]);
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

} // namespace narrow_detail

template<bool UseNarrow = true>
inline retained_two_step_result retain_parallel_two_steps_narrow_map(const problem& P)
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

    if constexpr (UseNarrow) {
    if (first_component_count <= 65536) {
        // Range construction converts each finalized label once. Its O(n)
        // allocation, writes and old-map deallocation are inside solver time.
        std::vector<std::uint16_t> compact(first_component.begin(), first_component.end());
        KKT_WORK_ADD(initialized_slots, n);
        KKT_WORK_ADD(contraction_vertex_visits, n);
        narrow_detail::record_dispatch(true, n, first_component_count);
        std::vector<int>().swap(first_component);
        return narrow_detail::finish(P, std::move(edges1), std::move(compact), first_component_count);
    }
    }
    narrow_detail::record_dispatch(false, n, first_component_count);
    return narrow_detail::finish(P, std::move(edges1), std::move(first_component), first_component_count);
}

} // namespace kkt_experiment
#endif
