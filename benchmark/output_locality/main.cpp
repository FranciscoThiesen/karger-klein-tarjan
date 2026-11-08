#include "../../kkt/experimental_vertex_layout.hpp"
#include "../core_attachment_fixtures.hpp"
#include "../common_graph_fixtures.hpp"
#include "../mst_certificate.hpp"
#include "../work_metrics.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdlib>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
#ifdef __APPLE__
#include <mach/mach_time.h>
#endif

#ifndef KKT_LOCALITY_CONFIG
#define KKT_LOCALITY_CONFIG "unspecified"
#endif

namespace {
void require(bool value, const std::string& message) {
    if (!value) throw std::runtime_error(message);
}

std::uint64_t cpu_ns() {
    timespec ts{};
    require(clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts) == 0, "process clock failed");
    return std::uint64_t(ts.tv_sec) * 1000000000ULL + ts.tv_nsec;
}
std::uint64_t wall_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
std::uint64_t continuous_ns() {
#ifdef __APPLE__
    static const mach_timebase_info_data_t info = [] {
        mach_timebase_info_data_t value{};
        require(mach_timebase_info(&value) == KERN_SUCCESS, "continuous clock failed");
        return value;
    }();
    return static_cast<std::uint64_t>(
        static_cast<__uint128_t>(mach_continuous_time()) * info.numer / info.denom);
#else
    return wall_ns();
#endif
}

std::vector<int> oracle_ids(const problem& input) {
    std::vector<std::size_t> order(input.graph_edges.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](auto a, auto b) {
        return input.graph_edges[a].cost < input.graph_edges[b].cost;
    });
    for (std::size_t i = 1; i < order.size(); ++i)
        require(input.graph_edges[order[i-1]].cost != input.graph_edges[order[i]].cost,
                "exact oracle requires distinct edge weights");
    benchmark_validation::detail::DisjointSet dsu(input.num_vertices);
    std::vector<int> result;
    for (auto i : order) {
        const auto& e = input.graph_edges[i];
        require(e.from >= 0 && e.from < input.num_vertices &&
                e.to >= 0 && e.to < input.num_vertices && e.from != e.to,
                "invalid edge");
        if (dsu.unite(e.from, e.to)) result.push_back(e.id);
    }
    std::sort(result.begin(), result.end());
    require(std::adjacent_find(result.begin(), result.end()) == result.end(),
            "fixture IDs must be unique");
    return result;
}

// Exposing the vector API is an explicit build choice. Every arm in a binary
// uses the same result contract; no cross-contract speedup is called locality.
auto solve(problem& input, unsigned seed) {
#ifdef KKT_LOCALITY_VECTOR_API
    return kkt_edge_ids(input, seed);
#else
    return kkt(input, seed);
#endif
}
auto execute(problem& input, unsigned seed, int arm) {
    if (arm == 0) return solve(input, seed);
    problem transformed = arm == 1 ? input
        : kkt_experiment::pack_vertices_by_degree(input);
    return solve(transformed, seed);
    // transformed and all preparation temporaries are destroyed before this
    // function returns, hence included in the timed interval.
}

template<class Result>
void check_result(const Result& result, const std::vector<int>& expected) {
    std::vector<int> ids(result.begin(), result.end());
    std::sort(ids.begin(), ids.end());
    require(ids == expected, "selected IDs differ from independent Kruskal/DSU oracle");
}

std::uint64_t fingerprint(const problem& input) {
    std::uint64_t value = 14695981039346656037ULL;
    const auto add = [&](std::uint32_t word) {
        value ^= word;
        value *= 1099511628211ULL;
    };
    add(input.num_vertices);
    for (const auto& e : input.graph_edges) {
        add(e.from); add(e.to); add(e.cost); add(e.id);
    }
    return value;
}

struct LayoutFacts {
    std::uint64_t threshold = 0, hot_vertices = 0, hot_endpoints = 0;
    std::uint64_t moved_vertices = 0;
};

LayoutFacts check_layout(const problem& input, const problem& packed) {
    require(input.num_vertices == packed.num_vertices &&
            input.max_edge_id == packed.max_edge_id &&
            input.graph_edges.size() == packed.graph_edges.size(), "layout metadata mismatch");
    const int n = input.num_vertices;
    std::vector<std::uint64_t> degree(n);
    for (const auto& e : input.graph_edges) { ++degree[e.from]; ++degree[e.to]; }
    LayoutFacts facts;
    if (n == 0) return facts;
    const std::uint64_t endpoints = input.graph_edges.size() * 2ULL;
    facts.threshold = endpoints / n + (endpoints % n != 0);
    // Independent two-pass construction rather than the production cursors.
    std::vector<int> inverse;
    for (int v = 0; v < n; ++v) if (degree[v] >= facts.threshold) {
        inverse.push_back(v); ++facts.hot_vertices; facts.hot_endpoints += degree[v];
    }
    for (int v = 0; v < n; ++v) if (degree[v] < facts.threshold) inverse.push_back(v);
    std::vector<int> forward(n, -1);
    for (int i = 0; i < n; ++i) {
        require(forward[inverse[i]] == -1, "layout is not a bijection");
        forward[inverse[i]] = i;
        facts.moved_vertices += inverse[i] != i;
    }
    for (std::size_t i = 0; i < input.graph_edges.size(); ++i) {
        const auto& a = input.graph_edges[i]; const auto& b = packed.graph_edges[i];
        require(b.from == forward[a.from] && b.to == forward[a.to] &&
                a.cost == b.cost && a.id == b.id, "encoded edge mismatch");
    }
    return facts;
}

problem fixture(const std::string& family, int n, unsigned seed) {
    benchmark_fixtures::Graph graph;
    if (benchmark_attachments::known(family)) {
        graph = benchmark_attachments::make_fixture({family, n, 32, 0}, seed).graph;
    } else if (benchmark_common::is_grid(family)) {
        graph = benchmark_common::make_graph({family, n}, seed);
    } else graph = benchmark_fixtures::make_graph({family, n}, seed);
    std::vector<Edge> edges; edges.reserve(graph.size());
    for (const auto& e : graph) edges.emplace_back(e);
    return problem(n, std::move(edges));
}

void self_test() {
    std::vector<problem> cases;
    cases.emplace_back(0, std::vector<Edge>{});
    cases.emplace_back(7, std::vector<Edge>{});
    cases.emplace_back(2, std::vector<Edge>{{0,1,-13, std::numeric_limits<int>::min()}});
    cases.emplace_back(9, std::vector<Edge>{
        {0,1,7,-1}, {1,2,-4, std::numeric_limits<int>::max()},
        {0,2,3,0}, {3,4,-7,-100}, {4,5,19,234}, {3,5,23,-87},
        {0,1,29,743}});
    for (const char* family : {"leaf_hierarchy4", "leaf_shuffled4", "random_32",
                              "grid2d_random", "star", "hierarchical_path"})
        for (unsigned seed : {19000013U, 19000043U})
            cases.push_back(fixture(family, benchmark_attachments::known(family) ? 1024 : 256, seed));
    std::size_t solves = 0;
    for (auto& input : cases) {
        const auto original = input.graph_edges;
        const auto expected = oracle_ids(input);
        auto packed = kkt_experiment::pack_vertices_by_degree(input);
        check_layout(input, packed);
        for (unsigned seed : {0U, 1U, 42U, 4294967295U})
            for (int arm = 0; arm < 3; ++arm) {
                check_result(execute(input, seed, arm), expected);
                require(input.graph_edges == original, "input mutated");
                ++solves;
            }
    }
    std::cout << "{\"type\":\"self_test\",\"status\":\"pass\",\"fixtures\":"
              << cases.size() << ",\"solves\":" << solves << "}\n";
}

void run(const std::string& family, int n, unsigned graph_seed, unsigned solver_seed,
         bool reverse) {
    auto input = fixture(family, n, graph_seed);
    const auto expected = oracle_ids(input);
    const auto original_fingerprint = fingerprint(input);
    LayoutFacts facts;
    {
        auto packed = kkt_experiment::pack_vertices_by_degree(input);
        facts = check_layout(input, packed);
        require(oracle_ids(packed) == expected, "layout changes reference MST");
    }
    std::cout << "{\"type\":\"case\",\"family\":\"" << family << "\",\"n\":" << n
              << ",\"m\":" << input.graph_edges.size() << ",\"graph_seed\":" << graph_seed
              << ",\"solver_seed\":" << solver_seed << ",\"config\":\"" << KKT_LOCALITY_CONFIG
#ifdef KKT_LOCALITY_VECTOR_API
              << "\",\"result_contract\":\"vector"
#else
              << "\",\"result_contract\":\"unordered_set"
#endif
              << "\",\"reverse\":" << (reverse ? "true" : "false")
              << ",\"fingerprint\":" << original_fingerprint << ",\"threshold\":" << facts.threshold
              << ",\"hot_vertices\":" << facts.hot_vertices << ",\"hot_endpoints\":" << facts.hot_endpoints
              << ",\"moved_vertices\":" << facts.moved_vertices << "}\n" << std::flush;
    const char* names[] = {"original", "identity_copy", "degree_packed"};
#ifdef KKT_ENABLE_WORK_STATS
    for (int arm = 0; arm < 3; ++arm) {
        kkt_work::WorkStats work;
        {
            kkt_work::ScopedWorkStats scope(work);
            check_result(execute(input, solver_seed, arm), expected);
        }
        std::cout << "{\"type\":\"work\",\"arm\":\"" << names[arm] << "\",\"solver_only\":true";
        for (const auto& field : benchmark_work::fields)
            std::cout << ",\"" << field.name << "\":" << work.*(field.member);
        std::cout << "}\n";
    }
    std::cout << "{\"type\":\"complete\",\"status\":\"pass\",\"calls\":3}\n";
    return;
#endif
    const std::array<std::array<int,3>,6> orders{{{{0,1,2}},{{1,2,0}},{{2,0,1}},
                                                {{2,1,0}},{{0,2,1}},{{1,0,2}}}};
    std::size_t call = 0;
    for (int round = -1; round < 6; ++round) {
        auto order = round < 0 ? orders[0] : orders[round];
        if (reverse) std::reverse(order.begin(), order.end());
        for (int arm : order) {
            double load[3]{};
            const int load_count = getloadavg(load, 3);
            const auto continuous_before = continuous_ns(), wall_before = wall_ns(), cpu_before = cpu_ns();
            auto selected = execute(input, solver_seed, arm);
            const auto cpu_after = cpu_ns(), wall_after = wall_ns(), continuous_after = continuous_ns();
            check_result(selected, expected);
            require(fingerprint(input) == original_fingerprint, "input fingerprint changed");
            const auto wall = wall_after - wall_before, continuous = continuous_after - continuous_before;
            const auto discrepancy = wall > continuous ? wall - continuous : continuous - wall;
            require(discrepancy < 10000000ULL + wall / 100, "continuous/steady clock discrepancy");
            std::cout << "{\"type\":\"call\",\"call\":" << call++ << ",\"round\":" << round
                      << ",\"warmup\":" << (round < 0 ? "true" : "false") << ",\"arm\":\"" << names[arm]
                      << "\",\"cpu_ns\":" << cpu_after-cpu_before << ",\"wall_ns\":" << wall
                      << ",\"continuous_ns\":" << continuous << ",\"selected\":" << selected.size()
                      << ",\"load1\":" << (load_count >= 1 ? load[0] : -1)
                      << ",\"oracle\":\"pass\"}\n" << std::flush;
        }
    }
    std::cout << "{\"type\":\"complete\",\"status\":\"pass\",\"calls\":" << call << "}\n";
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--self-test") self_test();
        else if (argc == 6) run(argv[1], std::stoi(argv[2]), std::stoul(argv[3]),
                              std::stoul(argv[4]), std::string(argv[5]) == "reverse");
        else throw std::runtime_error("usage: binary --self-test OR binary FAMILY N GRAPH_SEED SOLVER_SEED forward|reverse");
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n'; return 1;
    }
}
