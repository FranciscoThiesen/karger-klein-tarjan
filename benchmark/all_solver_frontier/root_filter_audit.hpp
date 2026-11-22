#pragma once

#include "kkt/kkt.hpp"
#include "benchmark/mst_certificate.hpp"
#include <algorithm>
#include <iostream>
#include <numeric>
#include <stdexcept>

namespace root_filter_audit {

inline void check(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

// The caller passes the actual root sample, its MSF's parent-position IDs,
// verifier marks, and survivor records, before the second recursive call.
inline void observe(const problem& root, const problem& sample,
                    const std::vector<int>& sample_tree,
                    const std::vector<unsigned char>& heavy,
                    const std::vector<Edge>& survivors) {
    if (!kkt_work::active || kkt_work::active->current_depth != 1) return;
    const auto& edges = root.graph_edges;
    check(heavy.size() == edges.size(), "incorrect verifier mark count");
    std::vector<bool> included(edges.size()), selected(edges.size());
    for (const auto& sampled : sample.graph_edges) {
        const int pos = sampled.id;
        check(pos >= 0 && size_t(pos) < edges.size() && !included[pos], "invalid sample position");
        check(sampled.cost == edges[pos].cost, "sample edge weight differs from parent");
        included[pos] = true;
    }
    for (int pos : sample_tree) {
        check(pos >= 0 && size_t(pos) < edges.size() && included[pos] && !selected[pos],
              "invalid sample tree position");
        selected[pos] = true;
    }
    // A sampled path uses only cheaper edges precisely when the endpoints
    // are already joined in this prefix. Examining connectivity BEFORE
    // adding the current edge keeps the sample tree's own edges light.
    std::vector<size_t> order(edges.size());
    std::iota(order.begin(), order.end(), size_t(0));
    std::sort(order.begin(), order.end(), [&](size_t a, size_t b) {
        return edges[a].cost < edges[b].cost;
    });
    benchmark_validation::detail::DisjointSet prefix(root.num_vertices);
    size_t light_count = 0;
    for (size_t i = 0; i < order.size(); ++i) {
        const size_t pos = order[i];
        const auto& e = edges[pos];
        check(!i || edges[order[i - 1]].cost < e.cost, "expected distinct weights");
        const bool light = prefix.find(e.from) != prefix.find(e.to);
        check(light == !heavy[pos], "prefix oracle disagrees with verifier");
        check((included[pos] && light) == selected[pos], "prefix oracle disagrees with sample tree");
        if (included[pos] && light) prefix.unite(e.from, e.to);
        light_count += light;
    }
    check(light_count == survivors.size(), "survivor count disagrees with prefix oracle");
    size_t j = 0;
    for (size_t i = 0; i < edges.size(); ++i)
        if (!heavy[i]) check(survivors.at(j++) == edges[i], "survivor record or order changed");
    check(j == survivors.size(), "survivor list has trailing records");
    std::cout << "{\"type\":\"root_filter_audit\",\"post_contraction_vertices\":" << root.num_vertices
              << ",\"post_contraction_edges\":" << edges.size() << ",\"sample_edges\":"
              << sample.graph_edges.size() << ",\"sample_tree_edges\":" << sample_tree.size()
              << ",\"sample_components_including_isolates\":" << prefix.components()
              << ",\"survivors\":" << light_count << ",\"discarded\":" << edges.size() - light_count
              << ",\"every_verifier_mark_sample_tree_membership_and_survivor_record_checked\":true}\n";
}

}  // namespace root_filter_audit
