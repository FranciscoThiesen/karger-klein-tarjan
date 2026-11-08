#ifndef KKT_MAP_WIDTH_ORACLE_HPP
#define KKT_MAP_WIDTH_ORACLE_HPP

#include "../../kkt/experimental_narrow_contraction.hpp"
#include <algorithm>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

namespace map_width_test {
inline void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

// Independent union-by-size partition, not production successor walking.
struct DSU {
    std::vector<int> parent;
    explicit DSU(int n) : parent(n, -1) {}
    int root(int v) {
        while (parent[v] >= 0) {
            if (parent[parent[v]] >= 0) parent[v] = parent[parent[v]];
            v = parent[v];
        }
        return v;
    }
    bool join(int a, int b) {
        a = root(a); b = root(b);
        if (a == b) return false;
        if (parent[a] > parent[b]) std::swap(a, b);
        parent[a] += parent[b]; parent[b] = a;
        return true;
    }
};

struct Step {
    std::vector<int> ids;
    problem quotient;
    int all_components;
};

// Build a materialized quotient independently. The bitmap deduplicates selected
// edge positions; union-find replaces successor walks; separate active/root
// tables replace the fused maps. Parallel crossing records retain input order.
inline Step one_step(const problem& input) {
    const int n = input.num_vertices;
    const auto& edges = input.graph_edges;
    std::vector<int> cheapest(n, -1);
    for (std::size_t i = 0; i < edges.size(); ++i) {
        const auto& e = edges[i];
        for (int v : {e.from, e.to})
            if (cheapest[v] == -1 || e.cost < edges[cheapest[v]].cost)
                cheapest[v] = static_cast<int>(i);
    }
    std::vector<unsigned char> emitted(edges.size(), 0);
    std::vector<int> selected;
    DSU partition(n);
    for (int v = 0; v < n; ++v) {
        const int pos = cheapest[v];
        if (pos == -1 || emitted[pos]) continue;
        emitted[pos] = 1;
        selected.push_back(edges[pos].id);
        partition.join(edges[pos].from, edges[pos].to);
    }
    std::vector<int> component(n, -1), root_label(n, -1);
    int count = 0;
    for (int v = 0; v < n; ++v) {
        const int root = partition.root(v);
        if (root_label[root] == -1) root_label[root] = count++;
        component[v] = root_label[root];
    }
    std::vector<unsigned char> active(count, 0);
    for (const auto& e : edges)
        if (component[e.from] != component[e.to])
            active[component[e.from]] = active[component[e.to]] = 1;
    std::vector<int> compact(count, -1);
    int active_count = 0;
    for (int c = 0; c < count; ++c) if (active[c]) compact[c] = active_count++;
    std::vector<Edge> remaining;
    for (const auto& e : edges) {
        const int a = component[e.from], b = component[e.to];
        if (a == b) continue;
        remaining.emplace_back(std::min(compact[a], compact[b]),
                               std::max(compact[a], compact[b]), e.cost, e.id);
    }
    return {std::move(selected), problem(active_count, std::move(remaining), input.max_edge_id), count};
}

inline kkt_experiment::retained_two_step_result two_steps(const problem& input) {
    auto first = one_step(input);
    if (first.quotient.graph_edges.empty())
        return {std::move(first.ids), {}, std::move(first.quotient), false};
    auto second = one_step(first.quotient);
    return {std::move(first.ids), std::move(second.ids), std::move(second.quotient), true};
}

inline void same_result(const kkt_experiment::retained_two_step_result& actual,
                        const kkt_experiment::retained_two_step_result& expected,
                        const std::string& context) {
    require(actual.edges1 == expected.edges1 && actual.edges2 == expected.edges2 &&
            actual.second_started == expected.second_started &&
            actual.reduced.num_vertices == expected.reduced.num_vertices &&
            actual.reduced.max_edge_id == expected.reduced.max_edge_id &&
            actual.reduced.graph_edges == expected.reduced.graph_edges,
            context + ": ordered two-step result differs");
}

inline std::vector<int> mst_ids(const problem& input) {
    std::vector<std::size_t> order(input.graph_edges.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](auto a, auto b) {
        return input.graph_edges[a].cost < input.graph_edges[b].cost;
    });
    for (std::size_t i = 1; i < order.size(); ++i)
        require(input.graph_edges[order[i-1]].cost != input.graph_edges[order[i]].cost,
                "full solver oracle requires distinct weights");
    DSU components(input.num_vertices);
    std::vector<int> answer;
    for (auto pos : order) {
        const auto& e = input.graph_edges[pos];
        require(e.from != e.to, "full solver fixture has a self-loop");
        if (components.join(e.from, e.to)) answer.push_back(e.id);
    }
    std::sort(answer.begin(), answer.end());
    require(std::adjacent_find(answer.begin(), answer.end()) == answer.end(), "duplicate selected IDs");
    return answer;
}

inline std::uint64_t fingerprint(const problem& input) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    const auto add = [&](std::uint32_t x) { hash ^= x; hash *= UINT64_C(1099511628211); };
    add(input.num_vertices);
    add(static_cast<std::uint32_t>(input.max_edge_id));
    add(static_cast<std::uint32_t>(static_cast<std::uint64_t>(input.max_edge_id) >> 32));
    for (const auto& e : input.graph_edges) { add(e.from); add(e.to); add(e.cost); add(e.id); }
    return hash;
}
} // namespace map_width_test
#endif
