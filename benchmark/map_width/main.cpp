#include "oracle.hpp"
#include "../core_attachment_fixtures.hpp"
#include "../common_graph_fixtures.hpp"
#include "../work_metrics.hpp"
#include <array>
#include <chrono>
#include <cstdlib>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <random>
#ifdef __APPLE__
#include <mach/mach_time.h>
#endif

// A second kkt.cpp translation unit renames only its external symbols. Its
// source overlay changes the fused-helper call and includes the new header.
std::vector<int> map_width_candidate_edge_ids(const problem&, unsigned int);
std::vector<int> map_width_wide_refactor_edge_ids(const problem&, unsigned int);

namespace {
using map_width_test::require;
using kkt_experiment::narrow_detail::MapWidthStats;
std::uint64_t cpu_ns() {
    timespec ts{};
    require(clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts) == 0, "CPU clock failed");
    return std::uint64_t(ts.tv_sec) * 1000000000ULL + ts.tv_nsec;
}
std::uint64_t wall_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}
std::uint64_t continuous_ns() {
#ifdef __APPLE__
    static const mach_timebase_info_data_t scale = [] {
        mach_timebase_info_data_t value{};
        require(mach_timebase_info(&value) == KERN_SUCCESS, "continuous clock failed");
        return value;
    }();
    return static_cast<std::uint64_t>(static_cast<__uint128_t>(mach_continuous_time()) * scale.numer / scale.denom);
#else
    return wall_ns();
#endif
}

auto solve(const problem& p, unsigned seed, int arm) {
    if (arm == 1) return map_width_wide_refactor_edge_ids(p, seed);
    if (arm == 2) return map_width_candidate_edge_ids(p, seed);
    return kkt_edge_ids(p, seed);
}

[[maybe_unused]] void equal_work(const kkt_work::WorkStats& baseline, const kkt_work::WorkStats& candidate,
                const MapWidthStats& widths) {
    for (const auto& field : benchmark_work::fields) {
        const std::string name(field.name);
        const auto extra = name == "initialized_slots" || name == "contraction_vertex_visits"
            ? widths.converted_vertices : 0;
        require(candidate.*(field.member) == baseline.*(field.member) + extra,
                "solver work changed beyond conversion: " + name);
    }
}

void check_prefix(const problem& input, const std::string& name) {
    const auto snapshot = input.graph_edges;
    const auto expected = map_width_test::two_steps(input);
    kkt_work::WorkStats work[3];
    MapWidthStats widths[3];
    kkt_experiment::retained_two_step_result results[3];
    for (int arm = 0; arm < 3; ++arm) {
#ifdef KKT_ENABLE_WORK_STATS
        kkt_work::ScopedWorkStats scope(work[arm]);
        kkt_experiment::narrow_detail::ScopedMapWidthStats width_scope(widths[arm]);
#endif
        if (arm == 0) results[arm] = kkt_experiment::retain_parallel_two_steps_compose_quotient_map(input);
        else if (arm == 1) results[arm] = kkt_experiment::retain_parallel_two_steps_narrow_map<false>(input);
        else results[arm] = kkt_experiment::retain_parallel_two_steps_narrow_map<true>(input);
        map_width_test::same_result(results[arm], expected, name + " arm=" + std::to_string(arm));
    }
    require(input.graph_edges == snapshot, name + ": prefix changed input");
#ifdef KKT_ENABLE_WORK_STATS
    equal_work(work[0], work[1], widths[1]);
    equal_work(work[0], work[2], widths[2]);
    const int components = map_width_test::one_step(input).all_components;
    require(widths[1].narrow_calls == 0 && widths[1].converted_vertices == 0 &&
            widths[1].wide_calls == (components > 1 ? 1U : 0U), name + ": forced-wide control narrowed");
    require(widths[2].narrow_calls == (components > 1 && components <= 65536 ? 1U : 0U),
            name + ": incorrect narrow dispatch");
    require(widths[2].wide_calls == (components > 65536 ? 1U : 0U), name + ": incorrect wide fallback");
#endif
}

void check_full(const problem& input, unsigned seed) {
    const auto snapshot = input.graph_edges;
    const auto expected = map_width_test::mst_ids(input);
    kkt_work::WorkStats work[3];
    MapWidthStats widths[3];
    std::vector<int> results[3];
    for (int arm = 0; arm < 3; ++arm) {
#ifdef KKT_ENABLE_WORK_STATS
        kkt_work::ScopedWorkStats scope(work[arm]);
        kkt_experiment::narrow_detail::ScopedMapWidthStats width_scope(widths[arm]);
#endif
        results[arm] = solve(input, seed, arm);
    }
    require(results[1] == results[0] && results[2] == results[0], "full solvers changed selected-vector order");
    std::sort(results[0].begin(), results[0].end());
    require(results[0] == expected, "full solver differs from independent Kruskal oracle");
    require(input.graph_edges == snapshot, "full solver changed input");
#ifdef KKT_ENABLE_WORK_STATS
    require(widths[1].narrow_calls == 0 && widths[1].converted_vertices == 0, "forced-wide solver narrowed");
    equal_work(work[0], work[1], widths[1]);
    equal_work(work[0], work[2], widths[2]);
#endif
}

problem paired_boundary(int pairs, int isolates = 0, bool detached_last = false) {
    std::vector<Edge> edges;
    for (int i = 0; i < pairs; ++i) edges.emplace_back(2*i, 2*i+1, -pairs+i, i);
    for (int i = 1; i < pairs - int(detached_last); ++i) {
        const int level = __builtin_ctz(static_cast<unsigned>(i));
        edges.emplace_back(2*i-1, 2*i, level*pairs+i, static_cast<int>(edges.size()));
    }
    for (std::size_t i = 0; i < edges.size(); ++i)
        edges[i].id = i == 1 ? INT32_MAX : INT32_MIN + static_cast<int>(i);
    return problem(2*pairs+isolates, std::move(edges), INT64_MAX);
}

problem fixture(const std::string& family, int n, unsigned seed) {
    benchmark_fixtures::Graph graph;
    if (benchmark_attachments::known(family))
        graph = benchmark_attachments::make_fixture({family,n,32,0}, seed).graph;
    else if (benchmark_common::is_grid(family)) graph = benchmark_common::make_graph({family,n}, seed);
    else graph = benchmark_fixtures::make_graph({family,n}, seed);
    std::vector<Edge> edges; edges.reserve(graph.size());
    for (const auto& e : graph) edges.emplace_back(e);
    return problem(n, std::move(edges));
}

void self_test() {
    std::vector<problem> cases;
    cases.emplace_back(0, std::vector<Edge>{});
    cases.emplace_back(7, std::vector<Edge>{});
    cases.emplace_back(9, std::vector<Edge>{{0,1,INT32_MIN,INT32_MAX}, {1,2,-7,INT32_MIN},
        {0,2,0,-1}, {3,4,7,0}, {4,5,INT32_MAX,131071}, {3,5,9,-999}});
    for (const char* family : {"leaf_hierarchy4","leaf_shuffled4","random_32","grid2d_random","star","hierarchical_path"})
        for (unsigned seed : {19000013U,19000043U})
            cases.push_back(fixture(family, benchmark_attachments::known(family) ? 1024 : 256, seed));
    std::mt19937 rng(20261107);
    for (int trial = 0; trial < 60; ++trial) {
        const int n = 3 + trial;
        std::vector<Edge> edges;
        const int m = 4*n;
        std::vector<int> weights(m); std::iota(weights.begin(), weights.end(), -m/2);
        std::shuffle(weights.begin(), weights.end(), rng);
        for (int i = 0; i < m; ++i) {
            const int a = int(rng() % n); int b = int(rng() % (n-1)); if (b >= a) ++b;
            edges.emplace_back(a,b,weights[i],i==0?INT32_MAX:INT32_MIN+i);
        }
        cases.emplace_back(n+trial%4, std::move(edges), INT64_MAX);
    }
    std::size_t prefix_cases = 0, solver_triples = 0;
    for (const auto& input : cases) {
        check_prefix(input, "small fixture"); ++prefix_cases;
        for (unsigned seed : {0U,42U,UINT32_MAX}) { check_full(input,seed); ++solver_triples; }
    }
    for (int components : {65535,65536,65537}) {
        auto chain = paired_boundary(components);
        check_prefix(chain, "paired boundary " + std::to_string(components)); ++prefix_cases;
        check_prefix(problem(components, std::vector<Edge>{}), "isolate boundary"); ++prefix_cases;
        // With exactly65536 first components, all IDs0..65535 are used and
        // exactly32768 final active labels remain after the second round.
        if (components == 65536) {
            const auto reduced = kkt_experiment::retain_parallel_two_steps_narrow_map(chain);
            require(reduced.reduced.num_vertices == 32768, "final narrow bound not exercised");
            check_full(chain,42); ++solver_triples;
        }
    }
    check_prefix(paired_boundary(65534,2), "high-label isolates"); ++prefix_cases;
    check_prefix(paired_boundary(65536,0,true), "inactive component label65535"); ++prefix_cases;
    // Prefix equivalence also tests tied minima/loops; full solver does not
    // claim support for these outside-domain inputs.
    for (int trial = 0; trial < 60; ++trial) {
        const int n = 1 + trial%23; std::vector<Edge> edges;
        for (int i = 0; i < 70; ++i) edges.emplace_back(rng()%n,rng()%n,int(rng()%7)-3,i);
        check_prefix(problem(n,std::move(edges)), "prefix-only ties/loops"); ++prefix_cases;
    }
    std::cout << "{\"type\":\"self_test\",\"status\":\"pass\",\"prefix_cases\":"
              << prefix_cases << ",\"full_solver_triples\":" << solver_triples << "}\n";
}

void run(const std::string& family, int n, unsigned graph_seed, unsigned solver_seed, bool reverse) {
    const auto input = fixture(family,n,graph_seed);
    const auto expected = map_width_test::mst_ids(input);
    const auto fingerprint = map_width_test::fingerprint(input);
    auto ordered = solve(input,solver_seed,0);
    auto sorted = ordered; std::sort(sorted.begin(),sorted.end());
    require(sorted == expected, "baseline fixture oracle failed");
    std::cout << "{\"type\":\"case\",\"family\":\"" << family << "\",\"n\":" << n
              << ",\"m\":" << input.graph_edges.size() << ",\"graph_seed\":" << graph_seed
              << ",\"solver_seed\":" << solver_seed << ",\"reverse\":" << (reverse?"true":"false")
              << ",\"result_contract\":\"vector\",\"fingerprint\":" << fingerprint << "}\n" << std::flush;
#ifdef KKT_ENABLE_WORK_STATS
    kkt_work::WorkStats work[3]; MapWidthStats widths[3];
    for (int arm = 0; arm < 3; ++arm) {
        kkt_work::ScopedWorkStats scope(work[arm]);
        kkt_experiment::narrow_detail::ScopedMapWidthStats width_scope(widths[arm]);
        require(solve(input,solver_seed,arm) == ordered, "work run changed ordered result");
    }
    require(widths[1].narrow_calls == 0 && widths[1].converted_vertices == 0, "forced-wide work run narrowed");
    equal_work(work[0],work[1],widths[1]);
    equal_work(work[0],work[2],widths[2]);
    std::cout << "{\"type\":\"work\",\"equivalence\":\"pass\",\"arms\":[\"baseline\",\"wide_refactor\",\"narrow\"]"
              << ",\"narrow_calls\":[" << widths[0].narrow_calls << ',' << widths[1].narrow_calls << ',' << widths[2].narrow_calls << ']'
              << ",\"wide_calls\":[" << widths[0].wide_calls << ',' << widths[1].wide_calls << ',' << widths[2].wide_calls << ']'
              << ",\"converted_vertices\":[" << widths[0].converted_vertices << ',' << widths[1].converted_vertices << ',' << widths[2].converted_vertices << ']'
              << ",\"largest_narrow_first_components\":" << widths[2].largest_narrow_first_components;
    for (const auto& field : benchmark_work::fields)
        std::cout << ",\"" << field.name << "\":[" << work[0].*(field.member) << ',' << work[1].*(field.member)
                  << ',' << work[2].*(field.member) << ']';
    std::cout << "}\n{\"type\":\"complete\",\"status\":\"pass\",\"calls\":3}\n";
    return;
#endif
    const std::array<std::array<int,3>,6> orders{{{{0,1,2}},{{1,2,0}},{{2,0,1}},
                                                {{2,1,0}},{{0,2,1}},{{1,0,2}}}};
    const char* names[] = {"baseline","wide_refactor","narrow"};
    int calls = 0;
    for (int round = -1; round < 6; ++round) {
        auto order = round < 0 ? orders[0] : orders[round];
        if (reverse) std::reverse(order.begin(),order.end());
        for (int arm : order) {
            double load[3]{}; const int load_count = getloadavg(load,3);
            const auto continuous_before = continuous_ns(), wall_before = wall_ns(), cpu_before = cpu_ns();
            const auto result = solve(input,solver_seed,arm);
            const auto cpu_after = cpu_ns(), wall_after = wall_ns(), continuous_after = continuous_ns();
            require(result == ordered, "timed result changed exact vector/order");
            require(map_width_test::fingerprint(input) == fingerprint, "timed solve changed input");
            const auto elapsed_wall = wall_after-wall_before, elapsed_continuous = continuous_after-continuous_before;
            const auto gap = elapsed_wall > elapsed_continuous ? elapsed_wall-elapsed_continuous : elapsed_continuous-elapsed_wall;
            require(gap < 10000000ULL+elapsed_wall/100, "continuous/steady clock guard failed");
            std::cout << "{\"type\":\"call\",\"call\":" << calls++ << ",\"round\":" << round
                      << ",\"warmup\":" << (round<0?"true":"false") << ",\"arm\":\"" << names[arm]
                      << "\",\"cpu_ns\":" << cpu_after-cpu_before << ",\"wall_ns\":" << elapsed_wall
                      << ",\"continuous_ns\":" << elapsed_continuous << ",\"selected\":" << result.size()
                      << ",\"load1\":" << (load_count>=1?load[0]:-1) << ",\"oracle\":\"pass\"}\n" << std::flush;
        }
    }
    std::cout << "{\"type\":\"complete\",\"status\":\"pass\",\"calls\":" << calls << "}\n";
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--self-test") self_test();
        else if (argc == 6) run(argv[1],std::stoi(argv[2]),std::stoul(argv[3]),std::stoul(argv[4]),std::string(argv[5])=="reverse");
        else throw std::runtime_error("usage: binary --self-test OR FAMILY N GRAPH_SEED SOLVER_SEED forward|reverse");
        return 0;
    } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
