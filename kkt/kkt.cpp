#include "kkt.hpp"
#include "random_sampling.hpp"
#include "../common/work_stats.hpp"
#include "../verifier/verifier_v2.hpp"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <limits>
#include <unordered_set>
#include <utility>
#include <vector>

using namespace std;

pair<vector<int>, problem> boruvka_step(const problem& P);

// Debugging macros
#define TRACE(x)
#define WATCH(x) TRACE(cout << #x " = " << x << endl)

namespace {

inline constexpr std::uint64_t pack_min_edge(int cost, int index) noexcept
{
    return (static_cast<std::uint64_t>(static_cast<std::uint32_t>(cost) ^ 0x80000000u) << 32) |
           static_cast<std::uint32_t>(index);
}

inline constexpr int unpack_min_edge(std::uint64_t packed) noexcept
{
    return packed == UINT64_MAX ? -1 : static_cast<int>(static_cast<std::uint32_t>(packed));
}

struct FusedContractionResult {
    vector<int> edges1;
    vector<int> edges2;
    problem reduced;
    bool ran_second = false;
};

// Two fused Boruvka contraction rounds that retain crossing parallel edges.
// KKT's sampling lemma and verifier accept multigraphs with distinct weights,
// so skipping simple-quotient deduplication and first-quotient materialization
// preserves expected O(n + m) complexity while avoiding extra edge passes.
FusedContractionResult fused_two_step_contraction(const problem& P)
{
    const int n = P.num_vertices;
    assert(P.graph_edges.size() <= static_cast<size_t>(numeric_limits<int>::max()));
    const int total_edges = static_cast<int>(P.graph_edges.size());
    vector<int> edges1;
    vector<int> first_component;
    int first_component_count = 0;

    {
        vector<std::uint64_t> minimum(n, UINT64_MAX);
        const auto edge_index = [&](int vertex) {
            return unpack_min_edge(minimum[vertex]);
        };
        KKT_WORK_ADD(contraction_calls, 1);
        KKT_WORK_ADD(contraction_vertices, n);
        KKT_WORK_ADD(contraction_edges, total_edges);
        KKT_WORK_ADD(initialized_slots, n);
        KKT_WORK_ADD(contraction_edge_visits, total_edges);
        constexpr int kPrefetchDist = 16;
        for (int i = 0; i < total_edges; ++i) {
            if (i + kPrefetchDist < total_edges) {
                __builtin_prefetch(&minimum[P.graph_edges[i + kPrefetchDist].from], 1);
                __builtin_prefetch(&minimum[P.graph_edges[i + kPrefetchDist].to], 1);
            }
            const Edge& edge = P.graph_edges[i];
            const std::uint64_t key = pack_min_edge(edge.cost, i);
            if (key < minimum[edge.from]) minimum[edge.from] = key;
            if (key < minimum[edge.to]) minimum[edge.to] = key;
        }

        edges1.reserve(min(n, total_edges));
        vector<int> succ(n, -1);
        KKT_WORK_ADD(initialized_slots, n);
        KKT_WORK_ADD(contraction_vertex_visits, n);
        for (int vertex = 0; vertex < n; ++vertex) {
            if (vertex + kPrefetchDist < n) {
                const int pf_idx = edge_index(vertex + kPrefetchDist);
                if (pf_idx != -1) __builtin_prefetch(&P.graph_edges[pf_idx]);
            }
            const int selected_index = edge_index(vertex);
            if (selected_index == -1) continue;
            const Edge& edge = P.graph_edges[selected_index];
            const int other = edge.from == vertex ? edge.to : edge.from;
            succ[vertex] = other;
            if (vertex <= other || edge_index(other) != selected_index) {
                edges1.push_back(edge.id);
            }
        }
        vector<std::uint64_t>().swap(minimum);

        const int unassigned = -n - 1;
        first_component.assign(n, unassigned);
        KKT_WORK_ADD(initialized_slots, n);
        KKT_WORK_ADD(contraction_vertex_visits, n);
        for (int start = 0; start < n; ++start) {
            if (first_component[start] != unassigned) continue;
            if (succ[start] == -1) {
                first_component[start] = first_component_count++;
                continue;
            }
            const int marker = -start - 1;
            int vertex = start;
            while (first_component[vertex] == unassigned) {
                KKT_WORK_ADD(contraction_vertex_visits, 1);
                KKT_WORK_ADD(contraction_arc_visits, 1);
                first_component[vertex] = marker;
                vertex = succ[vertex];
            }
            assert(first_component[vertex] >= 0 || first_component[vertex] == marker);
            const int component = first_component[vertex] >= 0
                ? first_component[vertex] : first_component_count++;
            vertex = start;
            while (first_component[vertex] == marker) {
                KKT_WORK_ADD(contraction_vertex_visits, 1);
                KKT_WORK_ADD(contraction_arc_visits, 1);
                first_component[vertex] = component;
                vertex = succ[vertex];
            }
        }
    }

    if (first_component_count <= 1) {
        return {std::move(edges1), {}, problem(0, vector<Edge>{}, P.max_edge_id), false};
    }

    // If round 1 collapsed the graph to at most 64 components (e.g., dense
    // hub/bipartite graphs), deduplicate crossing edges into an L1-resident
    // upper-triangular matrix in one pass and run round 2 on the tiny simple
    // quotient instead of carrying parallel edges across rounds.
    constexpr int kSmallQuotientLimit = 64;
    if (first_component_count <= kSmallQuotientLimit) {
        const int K = first_component_count;
        std::uint64_t best[kSmallQuotientLimit * kSmallQuotientLimit];
        for (int a = 0; a < K; ++a) {
            for (int b = a + 1; b < K; ++b) {
                best[a * K + b] = UINT64_MAX;
            }
        }
        KKT_WORK_ADD(initialized_slots, static_cast<std::uint64_t>(K * (K - 1) / 2));
        KKT_WORK_ADD(contraction_edge_visits, total_edges);
        constexpr int kPrefetchDist = 16;
        for (int i = 0; i < total_edges; ++i) {
            if (i + kPrefetchDist < total_edges) {
                __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].from]);
                __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].to]);
            }
            const Edge& edge = P.graph_edges[i];
            int a = first_component[edge.from];
            int b = first_component[edge.to];
            if (a == b) continue;
            if (a > b) std::swap(a, b);
            const std::uint64_t key = pack_min_edge(edge.cost, i);
            std::uint64_t& slot = best[a * K + b];
            if (key < slot) slot = key;
        }
        int compact[kSmallQuotientLimit];
        for (int a = 0; a < K; ++a) compact[a] = -1;
        int active_k = 0;
        vector<Edge> dedup1;
        dedup1.reserve(static_cast<size_t>(K * (K - 1) / 2));
        for (int a = 0; a < K; ++a) {
            for (int b = a + 1; b < K; ++b) {
                const std::uint64_t slot = best[a * K + b];
                if (slot == UINT64_MAX) continue;
                if (compact[a] == -1) compact[a] = active_k++;
                if (compact[b] == -1) compact[b] = active_k++;
                const Edge& orig = P.graph_edges[unpack_min_edge(slot)];
                dedup1.emplace_back(compact[a], compact[b], orig.cost, orig.id);
                KKT_WORK_ADD(edge_materializations, 1);
            }
        }
        KKT_WORK_ADD(contraction_output_vertices, active_k);
        KKT_WORK_ADD(contraction_output_edges, dedup1.size());
        if (dedup1.empty()) {
            return {std::move(edges1), {}, problem(0, vector<Edge>{}, P.max_edge_id), false};
        }
        auto [edges2, reduced2] = boruvka_step(problem(active_k, std::move(dedup1), P.max_edge_id));
        return {std::move(edges1), std::move(edges2), std::move(reduced2), true};
    }

    vector<std::uint64_t> minimum2(first_component_count, UINT64_MAX);
    KKT_WORK_ADD(initialized_slots, first_component_count);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    size_t first_crossing_edges = 0;
    int first_active_count = 0;
    constexpr int kPrefetchDist = 16;
    for (int i = 0; i < total_edges; ++i) {
        if (i + kPrefetchDist < total_edges) {
            __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].from]);
            __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].to]);
        }
        const Edge& edge = P.graph_edges[i];
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        if (from == to) continue;
        ++first_crossing_edges;
        const std::uint64_t key = pack_min_edge(edge.cost, i);
        if (minimum2[from] == UINT64_MAX) ++first_active_count;
        if (minimum2[to] == UINT64_MAX) ++first_active_count;
        if (key < minimum2[from]) minimum2[from] = key;
        if (key < minimum2[to]) minimum2[to] = key;
    }

    KKT_WORK_ADD(contraction_output_vertices, first_active_count);
    KKT_WORK_ADD(contraction_output_edges, first_crossing_edges);
    if (first_crossing_edges == 0) {
        return {std::move(edges1), {}, problem(0, vector<Edge>{}, P.max_edge_id), false};
    }

    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, first_active_count);
    KKT_WORK_ADD(contraction_edges, first_crossing_edges);
    const auto second_edge_index = [&](int component) {
        return unpack_min_edge(minimum2[component]);
    };
    vector<int> edges2;
    edges2.reserve(min(static_cast<size_t>(first_active_count), first_crossing_edges));
    vector<int> succ2(first_component_count, -1);
    KKT_WORK_ADD(initialized_slots, first_component_count);
    KKT_WORK_ADD(contraction_vertex_visits, first_component_count);
    for (int component = 0; component < first_component_count; ++component) {
        if (component + kPrefetchDist < first_component_count) {
            const int pf_idx = second_edge_index(component + kPrefetchDist);
            if (pf_idx != -1) __builtin_prefetch(&P.graph_edges[pf_idx]);
        }
        const int selected_index = second_edge_index(component);
        if (selected_index == -1) continue;
        const Edge& edge = P.graph_edges[selected_index];
        const int from = first_component[edge.from];
        const int to = first_component[edge.to];
        const int other = from == component ? to : from;
        succ2[component] = other;
        if (component <= other || second_edge_index(other) != selected_index) {
            edges2.push_back(edge.id);
        }
    }
    vector<std::uint64_t>().swap(minimum2);

    const int unassigned = -first_component_count - 1;
    vector<int> second_component(first_component_count, unassigned);
    KKT_WORK_ADD(initialized_slots, first_component_count);
    int second_component_count = 0;
    KKT_WORK_ADD(contraction_vertex_visits, first_component_count);
    for (int start = 0; start < first_component_count; ++start) {
        if (succ2[start] == -1 || second_component[start] != unassigned) continue;
        const int marker = -start - 1;
        int component = start;
        while (second_component[component] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            second_component[component] = marker;
            component = succ2[component];
        }
        assert(second_component[component] >= 0 || second_component[component] == marker);
        const int assigned = second_component[component] >= 0
            ? second_component[component] : second_component_count++;
        component = start;
        while (second_component[component] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            second_component[component] = assigned;
            component = succ2[component];
        }
    }

    if (second_component_count <= 1) {
        return {std::move(edges1), std::move(edges2),
                problem(0, vector<Edge>{}, P.max_edge_id), true};
    }

    if (second_component_count <= kSmallQuotientLimit) {
        const int K = second_component_count;
        KKT_WORK_ADD(contraction_vertex_visits, n);
        for (int vertex = 0; vertex < n; ++vertex) {
            const int sc = second_component[first_component[vertex]];
            first_component[vertex] = sc < 0 ? -1 : sc;
        }
        std::uint64_t best[kSmallQuotientLimit * kSmallQuotientLimit];
        for (int a = 0; a < K; ++a) {
            for (int b = a + 1; b < K; ++b) {
                best[a * K + b] = UINT64_MAX;
            }
        }
        KKT_WORK_ADD(initialized_slots, static_cast<std::uint64_t>(K * (K - 1) / 2));
        KKT_WORK_ADD(contraction_edge_visits, total_edges);
        for (int i = 0; i < total_edges; ++i) {
            if (i + kPrefetchDist < total_edges) {
                __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].from]);
                __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].to]);
            }
            const Edge& edge = P.graph_edges[i];
            int a = first_component[edge.from];
            int b = first_component[edge.to];
            if (a == b) continue;
            assert(a >= 0 && a < K && b >= 0 && b < K);
            if (a > b) std::swap(a, b);
            const std::uint64_t key = pack_min_edge(edge.cost, i);
            std::uint64_t& slot = best[a * K + b];
            if (key < slot) slot = key;
        }
        int compact[kSmallQuotientLimit];
        for (int a = 0; a < K; ++a) compact[a] = -1;
        int final_vertex_count = 0;
        vector<Edge> remaining_edges;
        remaining_edges.reserve(static_cast<size_t>(K * (K - 1) / 2));
        for (int a = 0; a < K; ++a) {
            for (int b = a + 1; b < K; ++b) {
                const std::uint64_t slot = best[a * K + b];
                if (slot == UINT64_MAX) continue;
                if (compact[a] == -1) compact[a] = final_vertex_count++;
                if (compact[b] == -1) compact[b] = final_vertex_count++;
                const Edge& orig = P.graph_edges[unpack_min_edge(slot)];
                remaining_edges.emplace_back(compact[a], compact[b], orig.cost, orig.id);
                KKT_WORK_ADD(edge_materializations, 1);
            }
        }
        KKT_WORK_ADD(contraction_output_vertices, final_vertex_count);
        KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
        return {std::move(edges1), std::move(edges2),
                problem(final_vertex_count, std::move(remaining_edges), P.max_edge_id), true};
    }

    // Compose round-1 and round-2 component maps in place, then emit crossing
    // edges and compact active round-2 components on the fly in a single pass.
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        const int sc = second_component[first_component[vertex]];
        first_component[vertex] = sc < 0 ? -1 : sc;
    }

    vector<int> compact2(second_component_count, -1);
    KKT_WORK_ADD(initialized_slots, second_component_count);
    vector<Edge> remaining_edges;
    remaining_edges.reserve(first_crossing_edges);
    int final_vertex_count = 0;
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (int i = 0; i < total_edges; ++i) {
        if (i + kPrefetchDist < total_edges) {
            __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].from]);
            __builtin_prefetch(&first_component[P.graph_edges[i + kPrefetchDist].to]);
        }
        const Edge& edge = P.graph_edges[i];
        const int raw_from = first_component[edge.from];
        const int raw_to = first_component[edge.to];
        if (raw_from == raw_to) continue;
        assert(raw_from >= 0 && raw_from < second_component_count);
        assert(raw_to >= 0 && raw_to < second_component_count);
        int from = compact2[raw_from];
        if (from == -1) {
            from = final_vertex_count++;
            compact2[raw_from] = from;
        }
        int to = compact2[raw_to];
        if (to == -1) {
            to = final_vertex_count++;
            compact2[raw_to] = to;
        }
        remaining_edges.emplace_back(from < to ? from : to,
                                     from < to ? to : from,
                                     edge.cost, edge.id);
        KKT_WORK_ADD(edge_materializations, 1);
    }
    KKT_WORK_ADD(contraction_output_vertices, final_vertex_count);
    KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
    return {std::move(edges1), std::move(edges2),
            problem(final_vertex_count, std::move(remaining_edges), P.max_edge_id), true};
}

}  // namespace

// Boruvka Step: reduces the number of vertices by at least half
// Returns: (selected edge IDs, reduced problem)
// Complexity: O(n + m)
pair<vector<int>, problem> boruvka_step(const problem& P)
{
    int n = P.num_vertices;
    vector<std::uint64_t> smallest_incident_edge(n, UINT64_MAX);
    int total_edges = static_cast<int>(P.graph_edges.size());
    KKT_WORK_ADD(contraction_calls, 1);
    KKT_WORK_ADD(contraction_vertices, n);
    KKT_WORK_ADD(contraction_edges, total_edges);
    KKT_WORK_ADD(initialized_slots, n);

    // Find minimum incident edge for each vertex without dereferencing back
    // into P.graph_edges on every comparison.
    constexpr int kMinPrefetchDist = 16;
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (int i = 0; i < total_edges; ++i) {
        if (i + kMinPrefetchDist < total_edges) {
            __builtin_prefetch(&smallest_incident_edge[P.graph_edges[i + kMinPrefetchDist].from]);
            __builtin_prefetch(&smallest_incident_edge[P.graph_edges[i + kMinPrefetchDist].to]);
        }
        const Edge& e = P.graph_edges[i];
        const std::uint64_t key = pack_min_edge(e.cost, i);
        if (key < smallest_incident_edge[e.from]) smallest_incident_edge[e.from] = key;
        if (key < smallest_incident_edge[e.to]) smallest_incident_edge[e.to] = key;
    }

    vector<int> selected_edges;
    selected_edges.reserve(min(n, total_edges));

    // Only an edge's endpoints can select it. If both do, the first endpoint
    // in vertex order emits it; otherwise its sole selecting endpoint does.
    // This preserves selected-ID order without an m-sized duplicate bitmap.
    vector<int> succ(n, -1);
    KKT_WORK_ADD(initialized_slots, n);
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int vertex = 0; vertex < n; ++vertex) {
        if (vertex + kMinPrefetchDist < n) {
            const int pf_idx = unpack_min_edge(smallest_incident_edge[vertex + kMinPrefetchDist]);
            if (pf_idx != -1) __builtin_prefetch(&P.graph_edges[pf_idx]);
        }
        const int edge_index = unpack_min_edge(smallest_incident_edge[vertex]);
        if (edge_index == -1) continue;
        const Edge& edge = P.graph_edges[edge_index];
        const int other = edge.from == vertex ? edge.to : edge.from;
        succ[vertex] = other;
        if (vertex <= other || unpack_min_edge(smallest_incident_edge[other]) != edge_index) {
            selected_edges.push_back(edge.id);
        }
    }
    vector<std::uint64_t>().swap(smallest_incident_edge);

    // Each non-isolated vertex points to its cheapest-edge neighbor. The
    // weak components of this functional graph are exactly the components
    // of the selected undirected edges; no adjacency lists are necessary.
    // Mark a successor walk, then finalize the same walk with either an
    // existing component ID or a new ID when it reaches its own cycle.
    // Every vertex is marked and finalized once. Isolated vertices are
    // singleton components. Ascending start vertices retain the previous
    // numbering by each component's smallest original vertex.
    const int unassigned = -n - 1;
    vector<int> super_node_id(n, unassigned);
    KKT_WORK_ADD(initialized_slots, n);
    int next_component_id = 0;
    KKT_WORK_ADD(contraction_vertex_visits, n);
    for (int start = 0; start < n; ++start) {
        if (super_node_id[start] != unassigned) continue;
        if (succ[start] == -1) {
            super_node_id[start] = next_component_id++;
            continue;
        }
        // Valid vertex indices are at most n-1, so this negative marker
        // cannot equal -n-1 or any finalized nonnegative component ID.
        const int marker = -start - 1;
        int vertex = start;
        while (super_node_id[vertex] == unassigned) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = marker;
            vertex = succ[vertex];
        }
        assert(super_node_id[vertex] >= 0 || super_node_id[vertex] == marker);
        const int component = super_node_id[vertex] >= 0
            ? super_node_id[vertex] : next_component_id++;
        vertex = start;
        while (super_node_id[vertex] == marker) {
            KKT_WORK_ADD(contraction_vertex_visits, 1);
            KKT_WORK_ADD(contraction_arc_visits, 1);
            super_node_id[vertex] = component;
            vertex = succ[vertex];
        }
    }

    // With at most one component every input edge is internal, including
    // the empty-graph case. No edge bucketing or degree scan is needed.
    if (next_component_id <= 1) {
        return {std::move(selected_edges), problem(0, vector<Edge>{}, P.max_edge_id)};
    }

    // Count active super-nodes and per-bucket crossing edges in a single pass.
    // comp_state[c] == -1 means isolated; >= 0 means active and stores how many
    // crossing edges have c as their smaller component endpoint.
    vector<int> comp_state(next_component_id, -1);
    KKT_WORK_ADD(initialized_slots, next_component_id);
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    int crossing_edges = 0;
    constexpr int kPrefetchDist = 16;
    for (int i = 0; i < total_edges; ++i) {
        if (i + kPrefetchDist < total_edges) {
            __builtin_prefetch(&super_node_id[P.graph_edges[i + kPrefetchDist].from]);
            __builtin_prefetch(&super_node_id[P.graph_edges[i + kPrefetchDist].to]);
        }
        const Edge& e = P.graph_edges[i];
        const int a = super_node_id[e.from];
        const int b = super_node_id[e.to];
        if (a != b) {
            const int lo = a < b ? a : b;
            const int hi = a < b ? b : a;
            comp_state[lo] = comp_state[lo] < 0 ? 1 : comp_state[lo] + 1;
            if (comp_state[hi] < 0) comp_state[hi] = 0;
            ++crossing_edges;
        }
    }

    if (crossing_edges == 0) {
        return {std::move(selected_edges), problem(0, vector<Edge>{}, P.max_edge_id)};
    }

    // Renumber active super-nodes in-place while building exact CSR bucket
    // offsets. Renumbering is strictly monotone on active components, so
    // min/max order of component IDs is preserved.
    vector<int> bucket_start;
    bucket_start.reserve(static_cast<size_t>(next_component_id) + 1);
    bucket_start.push_back(0);
    int next_non_isolated_id = 0;
    KKT_WORK_ADD(contraction_vertex_visits, next_component_id);
    for (int i = 0; i < next_component_id; ++i) {
        if (comp_state[i] >= 0) {
            bucket_start.push_back(bucket_start.back() + comp_state[i]);
            comp_state[i] = next_non_isolated_id++;
        }
    }
    KKT_WORK_ADD(initialized_slots, bucket_start.size());

    // Bucket crossing edges by smaller endpoint into contiguous CSR storage
    // (filled backwards per bucket to preserve exact LIFO tie-breaking).
    // Stamping destinations within each bucket keeps only its cheapest edge in
    // deterministic O(n+m) work, without linked-list pointer chasing or random
    // reads back into P.graph_edges during deduplication.
    struct BucketEdge { int to; int cost; int id; };
    vector<BucketEdge> bucket_edges(crossing_edges);
    vector<int> bucket_fill(bucket_start.begin() + 1, bucket_start.end());
    KKT_WORK_ADD(initialized_slots, static_cast<std::uint64_t>(crossing_edges));
    KKT_WORK_ADD(contraction_edge_visits, total_edges);
    for (int i = 0; i < total_edges; ++i) {
        if (i + kPrefetchDist < total_edges) {
            __builtin_prefetch(&super_node_id[P.graph_edges[i + kPrefetchDist].from]);
            __builtin_prefetch(&super_node_id[P.graph_edges[i + kPrefetchDist].to]);
        }
        const Edge& e = P.graph_edges[i];
        const int raw_a = super_node_id[e.from];
        const int raw_b = super_node_id[e.to];
        if (raw_a == raw_b) continue;
        const int a = comp_state[raw_a];
        const int b = comp_state[raw_b];
        const int from = a < b ? a : b;
        const int to = a < b ? b : a;
        bucket_edges[--bucket_fill[from]] = BucketEdge{to, e.cost, e.id};
    }

    vector<int> seen_from(next_non_isolated_id, -1);
    vector<int> output_index(next_non_isolated_id, -1);
    KKT_WORK_ADD(initialized_slots, 2ULL * static_cast<size_t>(next_non_isolated_id));
    vector<Edge> remaining_edges;
    const long long max_pairs = 1LL * next_non_isolated_id * (next_non_isolated_id - 1) / 2;
    remaining_edges.reserve(static_cast<size_t>(min<long long>(crossing_edges, max_pairs)));
    KKT_WORK_ADD(contraction_vertex_visits, next_non_isolated_id);
    for (int from = 0; from < next_non_isolated_id; ++from) {
        const int begin = bucket_start[from];
        const int end = bucket_start[from + 1];
        for (int k = begin; k < end; ++k) {
            if (k + kPrefetchDist < end) {
                const int next_to = bucket_edges[k + kPrefetchDist].to;
                __builtin_prefetch(&seen_from[next_to]);
                __builtin_prefetch(&output_index[next_to]);
            }
            KKT_WORK_ADD(contraction_edge_visits, 1);
            const BucketEdge& e = bucket_edges[k];
            const int to = e.to;
            if (seen_from[to] != from) {
                seen_from[to] = from;
                output_index[to] = static_cast<int>(remaining_edges.size());
                remaining_edges.emplace_back(from, to, e.cost, e.id);
                KKT_WORK_ADD(edge_materializations, 1);
            } else if (e.cost < remaining_edges[output_index[to]].cost) {
                remaining_edges[output_index[to]] = Edge(from, to, e.cost, e.id);
                KKT_WORK_ADD(edge_materializations, 1);
            }
        }
    }

    KKT_WORK_ADD(contraction_output_vertices, next_non_isolated_id);
    KKT_WORK_ADD(contraction_output_edges, remaining_edges.size());
    return {std::move(selected_edges),
            problem(next_non_isolated_id, std::move(remaining_edges), P.max_edge_id)};
}

// Remove isolates while consuming the existing edge vector. Only endpoints
// change: edge order, weights, IDs, and legacy metadata are preserved.
// Complexity: O(n + m)
static problem remove_isolated_vertices_owned(problem P)
{
    int prev_size = P.num_vertices;
    vector<int> degree(prev_size, 0);
    KKT_WORK_ADD(isolation_calls, 1);
    KKT_WORK_ADD(initialized_slots, prev_size);
    KKT_WORK_ADD(isolation_edge_visits, P.graph_edges.size());

    for (const Edge& e : P.graph_edges) {
        degree[e.from]++;
        degree[e.to]++;
    }

    // An empty vertex set has no minimum degree. It needs no compaction.
    if (prev_size == 0) return P;
    KKT_WORK_ADD(isolation_vertex_visits, prev_size);
    int min_degree = *min_element(degree.begin(), degree.end());
    if (min_degree > 0) return P;

    // Renumber non-isolated vertices
    int next_id = 0;
    vector<int> new_node_id(prev_size, -1);
    KKT_WORK_ADD(initialized_slots, prev_size);
    KKT_WORK_ADD(isolation_vertex_visits, prev_size);
    for (int i = 0; i < prev_size; ++i) {
        if (degree[i] > 0) {
            new_node_id[i] = next_id++;
        }
    }

    // Relabel the already-owned records instead of allocating/copying them.
    KKT_WORK_ADD(isolation_edge_visits, P.graph_edges.size());
    for (Edge& e : P.graph_edges) {
        e.from = new_node_id[e.from];
        e.to = new_node_id[e.to];
    }
    P.num_vertices = next_id;
    return P;
}

// Preserve the existing non-consuming entry point for callers with an lvalue.
problem remove_isolated_vertices(const problem& P)
{
    KKT_WORK_ADD(edge_materializations, P.graph_edges.size());
    return remove_isolated_vertices_owned(P);
}

// Sampling and filtering already construct temporary problems; transfer their
// vectors into the owned helper without a second allocation or edge copy.
static problem remove_isolated_vertices(problem&& P)
{
    return remove_isolated_vertices_owned(std::move(P));
}

// Random sampling consumes one draw per edge, preserving input order.
// Only a temporary recursive sample substitutes parent-graph positions for IDs;
// dense recursive subproblems (m > 4n) sample with probability 1/8 (improving
// the expected leading constant on m while preserving O(n + m) via a single
// universal potential), while sparse subproblems and the public wrapper use 1/2.
template <bool use_parent_positions>
static problem sample_edges(const problem& P, std::mt19937& rng)
{
    const bool use_eighth =
        use_parent_positions &&
        P.graph_edges.size() > 4ULL * static_cast<size_t>(P.num_vertices);
    vector<Edge> H;
    H.reserve(P.graph_edges.size() / (use_eighth ? 8u : 2u));
    KKT_WORK_ADD(sampling_calls, 1);
    KKT_WORK_ADD(sampling_edge_visits, P.graph_edges.size());

    if (use_eighth) {
        for (size_t position = 0; position < P.graph_edges.size(); ++position) {
            if ((rng() & 7u) == 0u) {
                const Edge& e = P.graph_edges[position];
                H.emplace_back(e.from, e.to, e.cost, static_cast<int>(position));
            }
        }
    } else {
        for (size_t position = 0; position < P.graph_edges.size(); ++position) {
            if (rng() & 1u) {
                const Edge& e = P.graph_edges[position];
                const int id = use_parent_positions ? static_cast<int>(position) : e.id;
                H.emplace_back(e.from, e.to, e.cost, id);
            }
        }
    }

    KKT_WORK_ADD(sampled_edges, H.size());
    KKT_WORK_ADD(edge_materializations, H.size());
    const std::int64_t max_id = use_parent_positions
        ? static_cast<std::int64_t>(P.graph_edges.size()) : P.max_edge_id;
    return remove_isolated_vertices(problem(P.num_vertices, std::move(H), max_id));
}

problem kkt_detail::random_sampling(const problem& P, std::mt19937& rng)
{
    return sample_edges<false>(P, rng);
}

// Accumulate cost of edges in solution
int get_solution_cost(const problem& P, const unordered_set<int>& used)
{
    int res = 0;
    for (const Edge& e : P.graph_edges) {
        if (used.count(e.id)) {
            res += e.cost;
        }
    }
    return res;
}

// Get MST edges from their indices
vector<Edge> get_mst_edges_from_problem(const unordered_set<int>& mst_id, const problem& P)
{
    vector<Edge> MST;
    MST.reserve(mst_id.size());
    for (const Edge& e : P.graph_edges) {
        if (mst_id.count(e.id)) {
            MST.push_back(e);
        }
    }
    return MST;
}

// Append only selected IDs; recursive work must scale with the current graph.
static void kkt_internal(const problem& P, std::mt19937& rng, vector<int>& result)
{
    KKT_WORK_RECURSION();
    KKT_WORK_ADD(kkt_calls, 1);
    KKT_WORK_ADD(kkt_vertices, P.num_vertices);
    KKT_WORK_ADD(kkt_edges, P.graph_edges.size());
    if (P.graph_edges.empty()) {
        return;
    }

    // Apply two Boruvka contraction rounds. On moderately dense and dense
    // graphs (m >= 3.5n), fuse both rounds while retaining crossing parallel
    // edges to skip CSR deduplication and first-quotient materialization; on
    // sparse graphs (m < 3.5n, e.g. 2D/3D grids and sparse trees), simple-
    // quotient boruvka_step collapses planar/sparse parallel edges cheaply.
    // Both paths perform O(n + m) work and shrink vertices by at least 4x.
    problem G;
    if (2ULL * P.graph_edges.size() >= 7ULL * static_cast<size_t>(P.num_vertices)) {
        auto contracted = fused_two_step_contraction(P);
        result.insert(result.end(), contracted.edges1.begin(), contracted.edges1.end());
        if (!contracted.ran_second) {
            return;
        }
        result.insert(result.end(), contracted.edges2.begin(), contracted.edges2.end());
        KKT_WORK_ROOT_SET(root_after_two_vertices, contracted.reduced.num_vertices);
        KKT_WORK_ROOT_SET(root_after_two_edges, contracted.reduced.graph_edges.size());
        if (contracted.reduced.num_vertices == 0 || contracted.reduced.graph_edges.empty()) {
            return;
        }
        G = std::move(contracted.reduced);
    } else {
        auto [edges1, reduced1] = boruvka_step(P);
        result.insert(result.end(), edges1.begin(), edges1.end());
        if (reduced1.graph_edges.empty() || reduced1.num_vertices == 0) {
            return;
        }
        auto [edges2, reduced2] = boruvka_step(reduced1);
        result.insert(result.end(), edges2.begin(), edges2.end());
        KKT_WORK_ROOT_SET(root_after_two_vertices, reduced2.num_vertices);
        KKT_WORK_ROOT_SET(root_after_two_edges, reduced2.graph_edges.size());
        if (reduced2.num_vertices == 0 || reduced2.graph_edges.empty()) {
            return;
        }
        G = std::move(reduced2);
    }

    // Temporary sample IDs are positions in this unchanged parent graph.
    // Recursive contraction/filtering preserves its input ID namespace.
    problem H = sample_edges<true>(G, rng);

    // Recursive KKT on sampled graph
    vector<int> kkt_h_result;
    kkt_internal(H, rng, kkt_h_result);

    // Recover the sampled forest directly in G's vertex/ID namespace.
    // H may renumber vertices, but its returned IDs still index G. Nested
    // samples use their own positions only to construct their own verifiers.
    vector<Edge> H_MSF;
    H_MSF.reserve(kkt_h_result.size());
    KKT_WORK_ADD(kkt_edge_visits, kkt_h_result.size());
    for (int position : kkt_h_result) {
        assert(position >= 0 && static_cast<size_t>(position) < G.graph_edges.size());
        H_MSF.push_back(G.graph_edges[static_cast<size_t>(position)]);
    }
    KKT_WORK_ADD(edge_materializations, H_MSF.size());

    // Find F-heavy edges directly from G.graph_edges without tuple copying.
    const auto heavy_marks = verifier_detail::heavy_edge_marks(G.graph_edges, H_MSF, G.num_vertices);

    // Filter out heavy edges
    vector<Edge> relevant_edges;
    relevant_edges.reserve(G.graph_edges.size());
    KKT_WORK_ADD(kkt_edge_visits, G.graph_edges.size());
    for (size_t i = 0; i < G.graph_edges.size(); ++i) {
        if (!heavy_marks[i]) {
            relevant_edges.push_back(G.graph_edges[i]);
        }
    }
    KKT_WORK_ADD(filtered_edges, relevant_edges.size());
    KKT_WORK_ADD(edge_materializations, relevant_edges.size());

    problem G_remaining = remove_isolated_vertices(
        problem(G.num_vertices, std::move(relevant_edges), P.max_edge_id));

    // Recursive KKT on remaining graph
    kkt_internal(G_remaining, rng, result);
}

// Return the already accumulated IDs without imposing a lookup container.
vector<int> kkt_edge_ids(const problem& P, unsigned int seed)
{
    if (P.graph_edges.empty()) {
        return {};
    }

    vector<int> selected_ids;
    std::mt19937 rng(seed);
    kkt_internal(P, rng, selected_ids);
    return selected_ids;
}

// Preserve the existing set-returning API and its hash-cost qualification.
unordered_set<int> kkt(problem& P, unsigned int seed)
{
    const auto selected_ids = kkt_edge_ids(P, seed);
    if (selected_ids.empty()) return {};
    KKT_WORK_ADD(hash_insert_items, selected_ids.size());
    // The result size is known. Reserve buckets once instead of repeatedly
    // growing and relinking the public set while inserting selected edges.
    unordered_set<int> result;
    result.reserve(selected_ids.size());
    result.insert(selected_ids.begin(), selected_ids.end());
    return result;
}
