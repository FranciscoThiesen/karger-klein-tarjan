// Untimed mechanism companion. Compile every linked TU with work stats enabled.
#include "../../kkt/kkt.hpp"
#include "../../kkt/experimental_multigraph_contraction.hpp"
#include "../../kruskal/kruskal.hpp"
#include "../core_attachment_fixtures.hpp"
#include "../mst_certificate.hpp"
#include "../work_metrics.hpp"

#include <algorithm>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#ifndef KKT_ENABLE_WORK_STATS
#error "Trace requires KKT_ENABLE_WORK_STATS in every linked translation unit"
#endif
#if !defined(KKT_EXPERIMENT_RETAIN_PARALLEL) || !defined(KKT_EXPERIMENT_PACKED_MINIMUM) || \
    !defined(KKT_EXPERIMENT_COMPOSE_QUOTIENT_MAP) || !defined(KKT_EXPERIMENT_EIGHTH_SAMPLING) || \
    !defined(KKT_EXPERIMENT_COMPRESSED_QUERIES) || !defined(KKT_EXPERIMENT_DEPTH_QUERIES) || \
    !defined(KKT_EXPERIMENT_PREFIX_LABEL_DEPTH) || !defined(KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS)
#error "Trace requires the same eight selected solver switches as the timing build"
#endif

std::pair<std::vector<int>, problem> boruvka_step(const problem&);

namespace {
using Graph = benchmark_validation::Graph;
using Stats = kkt_work::WorkStats;
struct Options {
    int n = 262144, density = 16;
    unsigned graph_seed = 35000011, solver_seed = 350003;
};
void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}
unsigned number(const std::string& text) {
    require(!text.empty() && text.find_first_not_of("0123456789") == std::string::npos,
            "invalid numeric argument");
    const auto value = std::stoull(text);
    require(value <= UINT32_MAX, "numeric argument overflow");
    return static_cast<unsigned>(value);
}
Options parse(int argc, char** argv) {
    Options options;
    std::vector<std::string> seen;
    for (int i = 1; i < argc; ++i) {
        const std::string key = argv[i];
        require(std::find(seen.begin(), seen.end(), key) == seen.end(), "duplicate option");
        seen.push_back(key);
        require(++i < argc, "missing argument");
        const unsigned value = number(argv[i]);
        if (key == "--n") {
            require(value <= 1048576, "trace n exceeds bounded companion domain");
            options.n = static_cast<int>(value);
        } else if (key == "--density") {
            require(value <= 32, "trace density exceeds bounded companion domain");
            options.density = static_cast<int>(value);
        } else if (key == "--graph-seed") options.graph_seed = value;
        else if (key == "--solver-seed") options.solver_seed = value;
        else throw std::runtime_error("unknown option: " + key);
    }
    benchmark_attachments::edge_count({"leaf_distance4", options.n, options.density, 0});
    return options;
}
void hash_add(std::uint64_t& hash, int value) {
    hash ^= static_cast<std::uint32_t>(value);
    hash *= UINT64_C(1099511628211);
}
std::uint64_t fingerprint(const Graph& graph, int n) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    hash_add(hash, n);
    for (const auto& [u, v, weight, id] : graph) {
        hash_add(hash, u); hash_add(hash, v); hash_add(hash, weight); hash_add(hash, id);
    }
    return hash;
}
std::uint64_t fingerprint(const problem& input) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    hash_add(hash, input.num_vertices);
    for (const auto& edge : input.graph_edges) {
        hash_add(hash, edge.from); hash_add(hash, edge.to);
        hash_add(hash, edge.cost); hash_add(hash, edge.id);
    }
    return hash;
}
std::uint64_t id_fingerprint(std::vector<int> ids) {
    std::sort(ids.begin(), ids.end());
    std::uint64_t hash = UINT64_C(14695981039346656037);
    for (int id : ids) hash_add(hash, id);
    return hash;
}
std::vector<int> ids_of(const Graph& graph) {
    std::vector<int> ids;
    for (const auto& edge : graph) ids.push_back(std::get<3>(edge));
    std::sort(ids.begin(), ids.end());
    return ids;
}
void validate(std::vector<int> ids, const std::vector<int>& expected) {
    std::sort(ids.begin(), ids.end());
    require(ids == expected, "complete selected IDs differ from certified unique MST");
}
void validate_subset(const std::vector<int>& ids, const std::vector<int>& expected) {
    for (int id : ids)
        require(std::binary_search(expected.begin(), expected.end(), id),
                "a contraction selected an edge outside the certified unique MST");
}
void print_stats(const Stats& stats) {
    std::cout << '{';
    bool first = true;
    for (const auto& field : benchmark_work::fields) {
        if (!first) std::cout << ',';
        first = false;
        std::cout << '"' << field.name << "\":" << stats.*field.member;
    }
    std::cout << '}';
}
void add_contraction_stats(Stats& total, const Stats& one) {
    // These scopes contain input conversion or contraction only: no recursion
    // depth/maximum/ROOT_SET fields are present, so their counters are additive.
    require(one.kkt_calls == 0 && one.max_depth == 0 && one.path_max_height == 0,
            "non-additive solver counters entered contraction accumulator");
    for (const auto& field : benchmark_work::fields) total.*field.member += one.*field.member;
}
void identity(const Options& options, const char* family, const char* arm,
              std::uint64_t graph_hash, std::uint64_t mst_hash) {
    std::cout << "\"family\":\"" << family << "\",\"arm\":\"" << arm
              << "\",\"n\":" << options.n << ",\"density\":" << options.density
              << ",\"graph_seed\":" << options.graph_seed << ",\"solver_seed\":" << options.solver_seed
              << ",\"graph_fingerprint\":\"" << graph_hash
              << "\",\"mst_fingerprint\":\"" << mst_hash << '"';
}
struct StepDigest {
    int input_n, output_n;
    std::size_t input_m, output_m, selected;
    std::uint64_t input_hash, output_hash, selected_hash;
};

std::vector<StepDigest> trace_continuation(const Graph& graph, const Options& options,
    const char* family, const char* arm, const std::vector<int>& expected,
    const std::vector<StepDigest>* composed_reference = nullptr)
{
    const bool fused = std::string(arm) == "retained_fused";
    const bool dedup = std::string(arm) == "deduplicating";
    const auto graph_hash = fingerprint(graph, options.n), mst_hash = id_fingerprint(expected);
    Stats total{};
    problem input;
    {
        kkt_work::ScopedWorkStats collect(total);
        input = problem(options.n, graph);
    }
    std::vector<int> selected;
    std::vector<StepDigest> digests;
    std::uint64_t explicit_call_input_edges = 0;
    std::size_t logical_round = 0;
    while (!input.graph_edges.empty()) {
        require(digests.size() < 64, "contraction failed to terminate in bounded rounds");
        const int input_n = input.num_vertices;
        const std::size_t input_m = input.graph_edges.size();
        const auto input_hash = fingerprint(input);
        Stats one{};
        std::vector<int> first, second;
        problem reduced;
        bool second_started = false;
        {
            kkt_work::ScopedWorkStats collect(one);
            if (fused) {
                auto result = kkt_experiment::retain_parallel_two_steps_compose_quotient_map(input);
                first = std::move(result.edges1); second = std::move(result.edges2);
                reduced = std::move(result.reduced); second_started = result.second_started;
            } else {
                auto result = dedup ? boruvka_step(input)
                    : kkt_experiment::retain_parallel_step_compose_quotient_map(input);
                first = std::move(result.first); reduced = std::move(result.second);
            }
        }
        const std::uint64_t rounds = second_started ? 2 : 1;
        require(one.contraction_calls == rounds && one.contraction_edges >= input_m &&
                one.contraction_vertices >= static_cast<std::uint64_t>(input_n),
                "logical contraction counters disagree with wrapper input");
        if (!second_started) require(one.contraction_edges == input_m, "unexpected second logical input");
        validate_subset(first, expected); validate_subset(second, expected);
        const auto output_hash = fingerprint(reduced);
        if (composed_reference) {
            require(fused && logical_round + rounds <= composed_reference->size(), "fused replay length");
            const auto& a = (*composed_reference)[logical_round];
            require(a.input_n == input_n && a.input_m == input_m && a.input_hash == input_hash &&
                    a.selected == first.size() && a.selected_hash == id_fingerprint(first),
                    "fused first selection differs from composed replay");
            const auto& last = (*composed_reference)[logical_round + rounds - 1];
            if (second_started) {
                require(a.output_n == static_cast<int>(one.contraction_vertices - input_n) &&
                        a.output_m == one.contraction_edges - input_m &&
                        last.selected == second.size() && last.selected_hash == id_fingerprint(second),
                        "fused second logical input/selection differs from composed replay");
            }
            require(last.output_n == reduced.num_vertices && last.output_m == reduced.graph_edges.size() &&
                    last.output_hash == output_hash, "fused quotient differs from composed replay digest");
        }
        selected.insert(selected.end(), first.begin(), first.end());
        selected.insert(selected.end(), second.begin(), second.end());
        explicit_call_input_edges += input_m;
        add_contraction_stats(total, one);
        std::cout << "{\"type\":\"contraction_trace\",";
        identity(options, family, arm, graph_hash, mst_hash);
        std::cout << ",\"call\":" << digests.size() << ",\"first_logical_round\":" << logical_round
                  << ",\"logical_rounds\":" << rounds << ",\"input_n\":" << input_n
                  << ",\"input_m\":" << input_m << ",\"output_n\":" << reduced.num_vertices
                  << ",\"output_m\":" << reduced.graph_edges.size()
                  << ",\"selected_ids_count\":" << first.size() + second.size()
                  << ",\"first_selected_count\":" << first.size() << ",\"second_selected_count\":" << second.size()
                  << ",\"first_selected_sorted_fingerprint\":\"" << id_fingerprint(first)
                  << "\",\"second_selected_sorted_fingerprint\":\"" << id_fingerprint(second)
                  << "\",\"input_fingerprint\":\"" << input_hash << "\",\"output_fingerprint\":\"" << output_hash
                  << "\",\"explicit_call_input_edges_sum\":" << explicit_call_input_edges
                  << ",\"logical_round_input_edges_sum\":" << total.contraction_edges
                  << ",\"physical_contraction_edge_visits_sum\":" << total.contraction_edge_visits
                  << ",\"selected_ids_are_oracle_subset\":true,\"composed_digest_replay\":";
        if (composed_reference) std::cout << "true"; else std::cout << "null";
        std::cout << ",\"work\":"; print_stats(one); std::cout << "}\n" << std::flush;
        digests.push_back({input_n, reduced.num_vertices, input_m, reduced.graph_edges.size(), first.size(),
                           input_hash, output_hash, id_fingerprint(first)});
        logical_round += rounds;
        input = std::move(reduced);
    }
    if (composed_reference) require(logical_round == composed_reference->size(), "incomplete fused replay");
    validate(selected, expected);
    std::cout << "{\"type\":\"continuation_complete\",";
    identity(options, family, arm, graph_hash, mst_hash);
    std::cout << ",\"calls\":" << digests.size() << ",\"logical_rounds\":" << logical_round
              << ",\"selected_ids_count\":" << selected.size()
              << ",\"explicit_call_input_edges_sum\":" << explicit_call_input_edges
              << ",\"logical_round_input_edges_sum\":" << total.contraction_edges
              << ",\"physical_contraction_edge_visits_sum\":" << total.contraction_edge_visits
              << ",\"oracle\":true,\"work\":";
    print_stats(total); std::cout << "}\n" << std::flush;
    return digests;
}

void trace_kkt(const Graph& graph, const Options& options, const char* family,
               const std::vector<int>& expected) {
    Stats work{};
    std::vector<int> selected;
    {
        kkt_work::ScopedWorkStats collect(work);
        problem input(options.n, graph);
        selected = kkt_edge_ids(input, options.solver_seed);
    }
    validate(selected, expected);
    require(work.current_depth == 0 && work.kkt_calls > 0, "invalid full-recursion work collection");
    std::cout << "{\"type\":\"kkt_complete\",";
    identity(options, family, "kkt", fingerprint(graph, options.n), id_fingerprint(expected));
    std::cout << ",\"selected_ids_count\":" << selected.size()
              << ",\"scope\":\"input_conversion_and_complete_recursive_call\",\"oracle\":true,\"work\":";
    print_stats(work); std::cout << "}\n" << std::flush;
}
void run(const Options& options) {
    auto distance = benchmark_attachments::make_fixture(
        {"leaf_distance4", options.n, options.density, 0}, options.graph_seed).graph;
    auto shuffled = benchmark_attachments::make_fixture(
        {"leaf_shuffled4", options.n, options.density, 0}, options.graph_seed).graph;
    require(distance.size() == shuffled.size(), "twin edge count differs");
    for (std::size_t i = 0; i < distance.size(); ++i) {
        const auto& a = distance[i]; const auto& b = shuffled[i];
        require(std::get<0>(a) == std::get<0>(b) && std::get<1>(a) == std::get<1>(b) &&
                std::get<3>(a) == std::get<3>(b), "twin topology/order/IDs differ");
    }
    std::cout << "{\"type\":\"trace_metadata\",\"schema\":\"kkt_frontier_work_trace_v1\","
                 "\"timing_claim\":false,\"topology_order_id_twins\":true,"
                 "\"explicit_call_input_edges\":\"one input length per helper invocation; fused invocations contain up to two rounds\","
                 "\"logical_round_input_edges\":\"contraction_edges includes the virtual first quotient in fused blocks\","
                 "\"physical_edge_visits\":\"instrumented loop edge visits, not unique edges or CPU instructions\","
                 "\"complete_work_scope\":\"input conversion plus complete algorithm; oracle, fingerprints, reporting and replay checks excluded\","
                 "\"kkt_scope\":\"all recursive branches; root_after_two fields alone describe the root\"}\n";
    for (const char* family : {"leaf_distance4", "leaf_shuffled4"}) {
        const Graph& graph = std::string(family) == "leaf_distance4" ? distance : shuffled;
        const auto tree = kruskal(graph, options.n);
        benchmark_validation::certify_mst(graph, tree, options.n);
        const auto expected = ids_of(tree);
        std::cout << "{\"type\":\"input_certificate\",";
        identity(options, family, "oracle", fingerprint(graph, options.n), id_fingerprint(expected));
        std::cout << ",\"m\":" << graph.size() << ",\"selected_ids_count\":" << expected.size()
                  << ",\"cycle_certificate\":true}\n" << std::flush;
        const auto replay = trace_continuation(graph, options, family, "retained_composed", expected);
        trace_continuation(graph, options, family, "retained_fused", expected, &replay);
        trace_continuation(graph, options, family, "deduplicating", expected);
        trace_kkt(graph, options, family, expected);
    }
    std::cout << "{\"type\":\"trace_complete\",\"families\":2,\"solver_outputs\":8,\"oracle\":true}\n";
}
} // namespace

int main(int argc, char** argv) {
    std::cout << std::boolalpha;
    try { run(parse(argc, argv)); }
    catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        std::cout << "{\"type\":\"trace_error\",\"pass\":false}\n";
        return 1;
    }
}
