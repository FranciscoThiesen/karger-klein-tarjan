// Filter-KKT against the repository's certified fixtures.
//
// Every fixture family used by the existing benchmarks is generated at small
// and medium sizes. The reference tree comes from the repository's Kruskal and
// is certified independently (connectivity, acyclicity, cycle optimality).
// Fixture weights are distinct, so the minimum spanning tree is unique and
// Filter-KKT must return exactly the same edge ids, under default parameters
// and under settings that force each internal path on small inputs.
#include "benchmark/common_graph_fixtures.hpp"
#include "benchmark/extended_graph_fixtures.hpp"
#include "benchmark/graph_fixtures.hpp"
#include "benchmark/mst_certificate.hpp"
#include "filter_kkt/filter_kkt.hpp"
#include "kruskal/kruskal.hpp"

#include <algorithm>
#include <iostream>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

namespace {

using benchmark_fixtures::Case;
using benchmark_fixtures::Graph;

struct Config {
    const char* name;
    fkkt::Params params;
};

std::vector<Config> configs() {
    std::vector<Config> result;
    result.push_back({"default", fkkt::Params()});
    fkkt::Params filter;  // filter path on small graphs; reserve band whenever it fits
    filter.min_dense_edges = 64;
    filter.dense_ratio = 2.0;
    filter.light_mult = 1.0;
    filter.reserve_slack = 0.0;
    filter.reserve_max_quantile = 0.95;
    result.push_back({"filter", filter});
    fkkt::Params sampling;  // uniform sampling and spine labels after every weak round
    sampling.min_dense_edges = 64;
    sampling.dense_ratio = 1.5;
    sampling.light_mult = 0.5;
    sampling.reserve = false;
    sampling.sample_mode = 1;
    sampling.good_cross = 0.02;
    sampling.direct_cross = 2.0;
    result.push_back({"sampling", sampling});
    fkkt::Params direct;  // tiny light prefix, then Kruskal straight from the input
    direct.min_dense_edges = 64;
    direct.dense_ratio = 1.1;
    direct.light_mult = 0.2;
    direct.good_cross = 0.0;
    direct.direct_cross = 0.0;
    result.push_back({"direct", direct});
    return result;
}

std::vector<int> sorted_ids(const Graph& tree) {
    std::vector<int> ids;
    ids.reserve(tree.size());
    for (const auto& edge : tree) ids.push_back(std::get<3>(edge));
    std::sort(ids.begin(), ids.end());
    return ids;
}

int checked = 0;

void check(const std::string& label, const Graph& graph, int n) {
    const Graph oracle = kruskal(graph, n);
    benchmark_validation::certify_mst(graph, oracle, n);
    const std::vector<int> expected = sorted_ids(oracle);
    for (const Config& config : configs()) {
        for (std::uint64_t seed : {std::uint64_t{1}, std::uint64_t{0x51ED270B}}) {
            fkkt::Params params = config.params;
            params.seed = seed;
            std::vector<int> got = fkkt::minimum_spanning_forest(n, graph, params);
            std::sort(got.begin(), got.end());
            if (got != expected)
                throw std::runtime_error(label + " [" + config.name + "]: edge set differs from the certified tree");
            ++checked;
        }
    }
}

}  // namespace

int main() {
    try {
        for (const bool smoke : {true, false}) {
            const std::vector<int> sizes = smoke ? std::vector<int>{64, 256} : std::vector<int>{1024, 4096};
            for (const char* family : {"random_4", "random_32", "random_128", "grid", "geometric_grid", "hub",
                                       "clustered", "planted_tree", "random_tree", "star", "hierarchical_path"})
                for (int n : sizes)
                    for (unsigned int seed : {17u, 42u})
                        check(std::string(family) + " n=" + std::to_string(n),
                              benchmark_fixtures::make_graph(Case{family, n}, seed, smoke), n);
            for (int n : smoke ? std::vector<int>{32, 64} : std::vector<int>{256, 512})
                check("complete n=" + std::to_string(n), benchmark_fixtures::make_graph(Case{"complete", n}, 17, smoke), n);
        }
        for (const Case& item : benchmark_extended::cases(true))
            check("extended " + item.family, benchmark_extended::make_graph(item, 42), item.n);
        for (const Case& item : benchmark_common::cases(true))
            check("common " + item.family, benchmark_common::make_graph(item, 42), item.n);
        // The same edges presented in weight order, either direction, take the in-order scan.
        for (const char* family : {"random_32", "grid", "hierarchical_path"}) {
            Graph sorted = benchmark_fixtures::make_graph(Case{family, 4096}, 7);
            std::sort(sorted.begin(), sorted.end(),
                      [](const auto& a, const auto& b) { return std::get<2>(a) < std::get<2>(b); });
            check(std::string(family) + " n=4096 sorted by weight", sorted, 4096);
            std::reverse(sorted.begin(), sorted.end());
            check(std::string(family) + " n=4096 sorted by weight, descending", sorted, 4096);
        }
        // Larger instances, where the default parameters take the filter path.
        check("random_32 n=65536", benchmark_fixtures::make_graph(Case{"random_32", 65536}, 999), 65536);
        check("random_128 n=16384", benchmark_fixtures::make_graph(Case{"random_128", 16384}, 999), 16384);
        check("hub n=65536", benchmark_fixtures::make_graph(Case{"hub", 65536}, 999), 65536);
        check("complete n=1024", benchmark_fixtures::make_graph(Case{"complete", 1024}, 999), 1024);
    } catch (const std::exception& error) {
        std::cerr << "FAILED: " << error.what() << '\n';
        return 1;
    }
    std::cout << "filter_kkt_test: " << checked << " runs matched their certified minimum spanning trees\n";
    return 0;
}
