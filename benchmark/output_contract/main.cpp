// Separate API-contract experiment; existing MST benchmark registrations stay unchanged.
#include "benchmark/benchmark.h"
#include "kkt/kkt.hpp"
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

namespace {
bool failed = false;
void measure(benchmark::State& state, bool vector_result, bool collisions) {
    try {
        const int k = static_cast<int>(state.range(0));
        std::unordered_set<int> bucket_probe;
        bucket_probe.reserve(k);
        const std::size_t stride = collisions ? bucket_probe.bucket_count() : 1;
        if ((k - 1) * stride > static_cast<std::size_t>(std::numeric_limits<int>::max()))
            throw std::runtime_error("IDs exceed the supported domain");
        std::vector<Edge> edges;
        std::vector<int> expected;
        for (int i = 0; i < k; ++i) {
            const int id = static_cast<int>(i * stride);
            edges.emplace_back(0, i + 1, i + 1, id);
            expected.push_back(id);
        }
        problem graph(k + 1, std::move(edges));
        // Tree topology is an independent exact oracle: every edge is required.
        // Both APIs are verified and warmed once outside the measurement loop.
        {
            auto ids = kkt_edge_ids(graph, 17);
            auto set = kkt(graph, 17);
            std::vector<int> set_ids(set.begin(), set.end());
            std::sort(ids.begin(), ids.end());
            std::sort(set_ids.begin(), set_ids.end());
            if (ids != expected || set_ids != expected)
                throw std::runtime_error("exact tree oracle failed");
        }
        for (auto unused : state) {
            (void)unused;
            if (vector_result) {
                auto result = kkt_edge_ids(graph, 17);
                benchmark::DoNotOptimize(result);
            } else {
                auto result = kkt(graph, 17);
                benchmark::DoNotOptimize(result);
            }
            // Output destruction is inside the timed scope for both APIs.
        }
        state.SetComplexityN(2LL * k + 1); // vertices + edges
        state.counters["vertices"] = k + 1;
        state.counters["edges"] = k;
        state.counters["id_stride"] = static_cast<double>(stride);
    } catch (const std::exception& error) {
        failed = true;
        state.SkipWithError(error.what());
    }
}
}

int main(int argc, char** argv) {
    if (argc < 2 || (std::string(argv[1]) != "forward" && std::string(argv[1]) != "reverse")) {
        std::cerr << "usage: output-contract forward|reverse [Google Benchmark flags]\n";
        return 1;
    }
    const bool reverse = std::string(argv[1]) == "reverse";
    std::vector<int> sizes{512, 1024, 2048, 4096, 8192, 16384, 32768};
    std::vector<int> variants{0, 1, 2, 3};
    if (reverse) { std::reverse(sizes.begin(), sizes.end()); std::reverse(variants.begin(), variants.end()); }
    for (int variant : variants) {
        const bool vector_result = (variant & 1) != 0;
        const bool collisions = (variant & 2) != 0;
        const std::string name = std::string(vector_result ? "vector/" : "legacy_set/") +
            (collisions ? "colliding_ids" : "dense_ids");
        auto* registration = benchmark::RegisterBenchmark(name.c_str(),
            [=](benchmark::State& state) { measure(state, vector_result, collisions); });
        for (int size : sizes) registration->Arg(size);
        registration->MinTime(0.04)->Repetitions(5)->MeasureProcessCPUTime()
            ->Unit(benchmark::kMicrosecond)->Complexity(benchmark::oAuto);
    }
    --argc; ++argv;
    benchmark::Initialize(&argc, argv);
    if (benchmark::ReportUnrecognizedArguments(argc, argv)) return 1;
    return benchmark::RunSpecifiedBenchmarks() == 0 || failed ? 1 : 0;
}
