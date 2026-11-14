#ifndef BENCHMARK_UNIT_COST_REGIMES_FIXTURES_HPP
#define BENCHMARK_UNIT_COST_REGIMES_FIXTURES_HPP

#include "../../kkt/kkt.hpp"
#include "../core_attachment_fixtures.hpp"
#include <algorithm>
#include <cstdint>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

// Prespecified locality controls. Permuted twins change endpoints only: edge
// record order, original IDs and distinct weight ranks remain byte-identical.
// The tiled forest is passed to one full KKT call, without component splitting.
namespace unit_cost_regimes {
inline constexpr int tile_vertices = 256;
inline constexpr int tile_edges = 8 * tile_vertices;

inline bool is_grid(const std::string& family) {
    return family == "local_grid" || family == "permuted_grid";
}
inline bool is_permuted(const std::string& family) {
    return family == "permuted_grid" || family == "permuted_tiled_forest256";
}
inline bool known(const std::string& family) {
    return is_grid(family) || family == "tiled_forest256" || family == "permuted_tiled_forest256";
}
inline std::uint64_t fingerprint(const problem& input) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    const auto add = [&](std::uint32_t x) { hash ^= x; hash *= UINT64_C(1099511628211); };
    add(input.num_vertices); add(static_cast<std::uint32_t>(input.max_edge_id));
    add(static_cast<std::uint32_t>(static_cast<std::uint64_t>(input.max_edge_id) >> 32));
    for (const auto& e : input.graph_edges) { add(e.from); add(e.to); add(e.cost); add(e.id); }
    return hash;
}
struct Fixture {
    problem input;
    std::vector<int> original_to_label;
    std::uint64_t canonical_fingerprint;
    int components;
};

inline Fixture make_fixture(const std::string& family, int n, unsigned seed) {
    if (!known(family) || n < 256 || n > (1 << 20) || (n & (n-1)) != 0)
        throw std::runtime_error("invalid unit-cost-regime family or size");
    std::vector<Edge> edges;
    int components = 1;
    if (is_grid(family)) {
        int side = 1;
        while (side * side < n) ++side;
        if (side * side != n) throw std::runtime_error("grid needs a square vertex count");
        const int m = 2*n - 2*side;
        edges.reserve(m);
        for (int row = 0; row < side; ++row) {
            for (int column = 0; column < side; ++column) {
                const int from = row*side + column;
                if (column+1 < side) edges.emplace_back(from,from+1,0,static_cast<int>(edges.size()));
                if (row+1 < side) edges.emplace_back(from,from+side,0,static_cast<int>(edges.size()));
            }
        }
        std::vector<int> ranks(m);
        std::iota(ranks.begin(),ranks.end(),1);
        std::mt19937 weight_rng(seed ^ 0x9e3779b9U);
        benchmark_continuation::detail::shuffle(ranks,weight_rng);
        for (int i = 0; i < m; ++i) edges[i].cost = ranks[i];
        if (static_cast<int>(edges.size()) != m) throw std::runtime_error("grid edge count mismatch");
    } else {
        if (n % tile_vertices) throw std::runtime_error("forest size must be a multiple of 256");
        const auto tile = benchmark_attachments::make_fixture({"leaf_hierarchy4",tile_vertices,8,0},seed).graph;
        if (static_cast<int>(tile.size()) != tile_edges) throw std::runtime_error("tile edge count mismatch");
        components = n/tile_vertices;
        edges.reserve(8*n);
        for (int block = 0; block < components; ++block) {
            for (const auto& [from,to,cost,id] : tile) {
                if (from < 0 || to < 0 || from >= tile_vertices || to >= tile_vertices ||
                    cost < 1 || cost > tile_edges || id < 0 || id >= tile_edges)
                    throw std::runtime_error("base tile exceeds offset domains");
                edges.emplace_back(from+block*tile_vertices,to+block*tile_vertices,
                                   cost+block*tile_edges,id+block*tile_edges);
            }
        }
    }
    problem input(n,std::move(edges));
    const auto canonical = fingerprint(input);
    std::vector<int> labels(n);
    std::iota(labels.begin(),labels.end(),0);
    if (is_permuted(family)) {
        std::mt19937 label_rng(seed ^ 0x243f6a88U);
        benchmark_continuation::detail::shuffle(labels,label_rng);
        for (auto& e : input.graph_edges) {
            e.from = labels[e.from]; e.to = labels[e.to];
        }
    }
    return {std::move(input),std::move(labels),canonical,components};
}
} // namespace unit_cost_regimes

#endif
