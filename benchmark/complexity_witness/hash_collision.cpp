// Untimed counterexample to constant-time public unordered_set insertion.
// The runner adds a counter to two unique-insertion loops in a temporary
// copy of the installed libc++ __hash_table; production sources are unchanged.
#include "kkt/kkt.hpp"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <limits>
#include <unordered_set>
#include <vector>

#ifndef KKT_HASH_WITNESS_CONFIG
#define KKT_HASH_WITNESS_CONFIG "default"
#endif

int main() {
    for (const int edges : {1024, 2048, 4096, 8192}) {
        std::unordered_set<int> probe;
        probe.reserve(static_cast<std::size_t>(edges));
        const std::size_t buckets = probe.bucket_count();
        assert(static_cast<std::uint64_t>(edges - 1) * buckets <=
               static_cast<std::uint64_t>(std::numeric_limits<int>::max()));
        kkt_work::WorkStats dense_stats;
        for (const bool collide : {false, true}) {
            const int stride = collide ? static_cast<int>(buckets) : 1;
            std::vector<Edge> graph;
            graph.reserve(edges);
            for (int i = 0; i < edges; ++i) {
                const int id = i * stride;
                assert(std::hash<int>{}(id) == static_cast<std::size_t>(id));
                // A star is already a tree: every edge is in its unique MST.
                graph.emplace_back(0, i + 1, i + 1, id);
            }
            problem input(edges + 1, std::move(graph));
            kkt_work::WorkStats stats;
            kkt_hash_probe::unique_insert_visits = 0;
            std::unordered_set<int> result;
            {
                kkt_work::ScopedWorkStats scope(stats);
                result = kkt(input, 17);
            }
            const std::uint64_t visits = kkt_hash_probe::unique_insert_visits;
            assert(result.size() == static_cast<std::size_t>(edges));
            assert(result.bucket_count() == buckets);
            std::vector<bool> seen(edges, false);
            for (int id : result) {
                assert(id >= 0 && id % stride == 0 && id / stride < edges);
                assert(!seen[id / stride]);
                seen[id / stride] = true;
            }
            assert(std::all_of(seen.begin(), seen.end(), [](bool x) { return x; }));
            std::size_t maximum_bucket = 0;
            for (std::size_t i = 0; i < buckets; ++i)
                maximum_bucket = std::max(maximum_bucket, result.bucket_size(i));
            const std::uint64_t expected = collide
                ? static_cast<std::uint64_t>(edges) * (edges - 1) / 2 : 0;
            assert(visits == expected);
            assert(maximum_bucket == (collide ? static_cast<std::size_t>(edges) : 1));
            assert(stats.kkt_calls == 1 && stats.contraction_calls == 1);
            assert(stats.sampling_calls == 0 && stats.verifier_calls == 0);
            assert(stats.hash_insert_items == static_cast<std::uint64_t>(edges));
            if (!collide) {
                dense_stats = stats;
            } else {
                assert(stats.kkt_edges == dense_stats.kkt_edges);
                assert(stats.contraction_vertex_visits == dense_stats.contraction_vertex_visits);
                assert(stats.contraction_edge_visits == dense_stats.contraction_edge_visits);
                assert(stats.contraction_arc_visits == dense_stats.contraction_arc_visits);
                assert(stats.initialized_slots == dense_stats.initialized_slots);
                assert(stats.edge_materializations == dense_stats.edge_materializations);
            }
            std::cout << "{\"configuration\":\"" << KKT_HASH_WITNESS_CONFIG
                      << "\",\"id_layout\":\"" << (collide ? "bucket_multiples" : "dense")
                      << "\",\"vertices\":" << edges + 1
                      << ",\"edges\":" << edges << ",\"buckets\":" << buckets
                      << ",\"id_stride\":" << stride
                      << ",\"maximum_bucket\":" << maximum_bucket
                      << ",\"unique_insert_node_visits\":" << visits
                      << ",\"expected_node_visits\":" << expected
                      << ",\"kkt_calls\":" << stats.kkt_calls
                      << ",\"contraction_calls\":" << stats.contraction_calls
                      << ",\"contraction_vertex_visits\":" << stats.contraction_vertex_visits
                      << ",\"contraction_edge_visits\":" << stats.contraction_edge_visits
                      << ",\"initialized_slots\":" << stats.initialized_slots
                      << ",\"hash_insert_items\":" << stats.hash_insert_items
                      << ",\"correctness\":\"pass\"}\n";
        }
    }
}
