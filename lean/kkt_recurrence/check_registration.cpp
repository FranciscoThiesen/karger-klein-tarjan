// Finite cross-check of the measured depth-query C++ path against counts and
// path maxima computed independently on every labeled forest up to six nodes.
#include "../../common/edge.hpp"
#include "../../common/work_stats.hpp"
#include "../../verifier/verifier_v2.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

#if !defined(KKT_ENABLE_WORK_STATS) || !defined(KKT_EXPERIMENT_COMPRESSED_QUERIES) || \
    !defined(KKT_EXPERIMENT_DEPTH_QUERIES) || !defined(KKT_EXPERIMENT_PREFIX_LABEL_DEPTH)
#error "Build both translation units with the measured depth-query configuration and counters."
#endif

using Record = std::tuple<int, int, int, int>;
constexpr int max_vertices = 6;
constexpr int infinity = std::numeric_limits<int>::max();

bool check_forest(int n, unsigned mask) {
    std::array<std::array<int, max_vertices>, max_vertices> path_max{};
    std::vector<Record> forest;
    std::vector<Edge> graph;
    unsigned pair_index = 0;
    const auto append = [&](int u, int v) {
        const int cost = static_cast<int>(graph.size()) + 1;
        graph.emplace_back(u, v, cost, cost);
    };
    for (int u = 0; u < n; ++u) {
        path_max[u].fill(infinity);
        path_max[u][u] = 0;
    }
    for (int u = 0; u < n; ++u) {
        append(u, u);
        for (int v = u + 1; v < n; ++v, ++pair_index) {
            append(u, v);
            if (mask & (1u << pair_index)) {
                forest.emplace_back(graph.back());
                path_max[u][v] = path_max[v][u] = graph.back().cost;
            }
            // Parallel records in both orientations with distinct weights.
            append(v, u);
            append(u, v);
        }
    }
    for (int k = 0; k < n; ++k)
        for (int i = 0; i < n; ++i)
            for (int j = 0; j < n; ++j)
                path_max[i][j] = std::min(path_max[i][j], std::max(path_max[i][k], path_max[k][j]));

    int components = 0;
    for (int i = 0; i < n; ++i) {
        bool first = true;
        for (int j = 0; j < i; ++j)
            if (path_max[i][j] != infinity) first = false;
        if (first) ++components;
    }
    if (static_cast<int>(forest.size()) != n - components) return false;

    std::uint64_t expected_calls = 0;
    std::vector<unsigned char> expected_marks;
    for (const auto& e : graph) {
        const int largest = path_max[e.from][e.to];
        if (e.from != e.to && largest != infinity) expected_calls += 2;
        expected_marks.push_back(e.from != e.to && largest < e.cost);
    }

    kkt_work::WorkStats stats;
    const kkt_work::ScopedWorkStats collect(stats);
    auto marks = verifier_detail::heavy_edge_marks(graph, forest, n);
    if (stats.verifier_queries != expected_calls || marks != expected_marks)
        throw std::runtime_error("depth-query verifier mismatch for n=" + std::to_string(n)
                                 + " mask=" + std::to_string(mask));
    return true;
}

int main() {
    unsigned total = 0;
    for (int n = 0; n <= max_vertices; ++n) {
        const int pairs = n * (n - 1) / 2;
        for (unsigned mask = 0; mask < (1u << pairs); ++mask) {
            if (check_forest(n, mask)) ++total;
        }
    }
    std::cout << total << " labeled forests passed for n = 0 through " << max_vertices << "\n";
}
