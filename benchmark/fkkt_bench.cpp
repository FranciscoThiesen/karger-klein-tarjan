// Filter-KKT versus reference implementations on one graph.
//
//   fkkt_bench --family gnm --n 1000000 --ratio 8 --weights u31
//   fkkt_bench --family fixture --fixture random_32 --n 65536 --algos fkkt,repo_kkt,repo_kruskal
//
// Every algorithm solves the same instance. Repetitions rotate the order of
// the algorithms. Each result is checked outside the timed region: its ids
// must name distinct input edges forming a forest with the reference edge
// count and total weight (reference: radix Kruskal; on distinct weights the
// minimum spanning forest is unique, so this pins the edge set).
//
// Timing boundaries
//   fkkt*, kruskal_*, filter_kruskal*, prim, boruvka
//       the call on the const Edge array, returning edge ids
//   prim_csr      Prim only; adjacency arrays are built beforehand
//   repo_*        the repository's original solvers on the tuple edge list,
//                 as timed by benchmark/diverse_benchmark.cpp
//   pbbs_serial, parlay_filter (builds with FKKT_EXTERNAL_BASELINES)
//                 the library call on its own pre-built input type
#include "common/edge.hpp"
#include "common_graph_fixtures.hpp"
#include "extended_graph_fixtures.hpp"
#include "filter_kkt/filter_kkt.hpp"
#include "fkkt_graphs.hpp"
#include "fkkt_repo_adapters.hpp"
#include "graph_fixtures.hpp"
#include "strong_baselines.hpp"
#ifdef FKKT_EXTERNAL_BASELINES
#include "external/external_baselines.hpp"
#endif

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <functional>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef __APPLE__
#include <pthread.h>
#include <pthread/qos.h>
#endif

namespace {

using Clock = std::chrono::steady_clock;
using fkkt_graphs::Graph;

struct Options {
    std::string family = "gnm";
    std::string fixture = "random_32";
    std::string weights = "u31";
    std::string order = "shuffled";
    std::string algos = "fkkt,kruskal_radix,filter_kruskal,kruskal_std,prim,boruvka";
    std::string file;
    std::string label;
    std::string csv;
    int n = 1 << 20;
    double ratio = 8;
    int k = 16;
    int clusters = 0;
    int reps = 5;
    std::uint64_t seed = 1;
    bool relabel = true;
    bool stats = false;
    fkkt::Params params;
};

Options parse(int argc, char** argv) {
    Options o;
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        const auto value = [&]() -> std::string {
            if (++i >= argc) throw std::runtime_error(arg + " needs a value");
            return argv[i];
        };
        if (arg == "--family") o.family = value();
        else if (arg == "--fixture") o.fixture = value();
        else if (arg == "--weights") o.weights = value();
        else if (arg == "--order") o.order = value();
        else if (arg == "--algos") o.algos = value();
        else if (arg == "--file") o.file = value();
        else if (arg == "--label") o.label = value();
        else if (arg == "--csv") o.csv = value();
        else if (arg == "--n") o.n = std::stoi(value());
        else if (arg == "--ratio") o.ratio = std::stod(value());
        else if (arg == "--k") o.k = std::stoi(value());
        else if (arg == "--clusters") o.clusters = std::stoi(value());
        else if (arg == "--reps") o.reps = std::stoi(value());
        else if (arg == "--seed") o.seed = std::stoull(value());
        else if (arg == "--no-relabel") o.relabel = false;
        else if (arg == "--stats") o.stats = true;
        else if (arg == "--dense-ratio") o.params.dense_ratio = std::stod(value());
        else if (arg == "--light-mult") o.params.light_mult = std::stod(value());
        else if (arg == "--min-dense") o.params.min_dense_edges = std::stoull(value());
        else if (arg == "--no-reserve") o.params.reserve = false;
        else if (arg == "--reserve-slack") o.params.reserve_slack = std::stod(value());
        else if (arg == "--reserve-max-quantile") o.params.reserve_max_quantile = std::stod(value());
        else if (arg == "--reserve-straggler-limit") o.params.reserve_straggler_limit = std::stod(value());
        else if (arg == "--good-cross") o.params.good_cross = std::stod(value());
        else if (arg == "--direct-cross") o.params.direct_cross = std::stod(value());
        else if (arg == "--sample-mode") o.params.sample_mode = std::stoi(value());
        else if (arg == "--sample-density") o.params.sample_density = std::stod(value());
        else if (arg == "--no-detect-sorted") o.params.detect_sorted = false;
        else throw std::runtime_error("unknown argument: " + arg);
    }
    return o;
}

// One of the repository's certified fixture families, by name.
Graph fixture_graph(const std::string& name, int n, unsigned int seed) {
    benchmark_fixtures::Graph tuples;
    const benchmark_fixtures::Case item{name, n};
    const auto& extended = benchmark_extended::families;
    const auto& common = benchmark_common::families;
    const bool shared = name == "hub" || name == "random_4";  // defined by the original fixtures
    if (!shared && std::find(extended.begin(), extended.end(), name) != extended.end())
        tuples = benchmark_extended::make_graph(item, seed);
    else if (!shared && std::find(common.begin(), common.end(), name) != common.end())
        tuples = benchmark_common::make_graph(item, seed);
    else tuples = benchmark_fixtures::make_graph(item, seed);
    Graph g;
    g.n = n;
    g.edges.reserve(tuples.size());
    for (const auto& t : tuples) fkkt_graphs::add(g, std::get<0>(t), std::get<1>(t), std::get<2>(t));
    return g;
}

Graph build(const Options& o) {
    fkkt_graphs::Rng rng(o.seed);
    Graph g;
    if (o.family == "fixture") {
        // Fixtures carry their own distinct weights, labels and edge order.
        g = fixture_graph(o.fixture, o.n, static_cast<unsigned int>(o.seed));
        fkkt_graphs::renumber_ids(g);
        return g;
    }
    bool own_weights = false;
    if (o.family == "gnm") g = fkkt_graphs::gnm(o.n, static_cast<std::int64_t>(o.ratio * o.n), rng);
    else if (o.family == "grid" || o.family == "grid8") {
        g = fkkt_graphs::grid2d(static_cast<int>(std::sqrt(static_cast<double>(o.n))), o.family == "grid8");
    } else if (o.family == "rmat") {
        int scale = 1;
        while ((1 << scale) < o.n) ++scale;
        g = fkkt_graphs::rmat(scale, static_cast<std::int64_t>(o.ratio * (1 << scale)), rng);
    } else if (o.family == "knn") {
        g = fkkt_graphs::knn(o.n, o.k, o.clusters, rng);
        own_weights = o.weights == "distance";
    } else if (o.family == "dimacs") {
        g = fkkt_graphs::read_dimacs(o.file);
        own_weights = o.weights == "file";
    } else throw std::runtime_error("unknown family: " + o.family);
    if (!own_weights) fkkt_graphs::assign_weights(g, o.weights, rng);
    if (o.relabel) fkkt_graphs::relabel_vertices(g, rng);
    fkkt_graphs::order_edges(g, o.order, rng);
    fkkt_graphs::renumber_ids(g);
    return g;
}

struct Check {
    std::int64_t weight = 0;
    std::size_t edges = 0;
};

Check check_forest(const Graph& g, const std::vector<int>& ids, const std::string& who) {
    fkkt::UnionFind uf(g.n);
    Check c;
    for (int id : ids) {
        if (id < 0 || static_cast<std::size_t>(id) >= g.edges.size()) throw std::runtime_error(who + ": id out of range");
        const Edge& e = g.edges[static_cast<std::size_t>(id)];
        const int a = uf.find(e.from), b = uf.find(e.to);
        if (a == b) throw std::runtime_error(who + ": result contains a cycle or a repeated edge");
        uf.link(a, b);
        c.weight += e.cost;
        ++c.edges;
    }
    return c;
}

struct Algorithm {
    std::string name;
    std::function<double(std::vector<int>&)> run;  // returns elapsed seconds, fills edge ids
};

template <class Call>
std::function<double(std::vector<int>&)> timed(Call call) {
    return [call](std::vector<int>& ids) {
        const auto start = Clock::now();
        ids = call();
        return std::chrono::duration<double>(Clock::now() - start).count();
    };
}

}  // namespace

int main(int argc, char** argv) {
#ifdef __APPLE__
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);  // stay on performance cores
#endif
    try {
        const Options o = parse(argc, argv);
        const auto t0 = Clock::now();
        const Graph g = build(o);
        const double build_seconds = std::chrono::duration<double>(Clock::now() - t0).count();
        const int n = g.n;
        const std::size_t m = g.edges.size();
        const Edge* e = g.edges.data();

        std::vector<std::string> names;
        {
            std::stringstream list(o.algos);
            std::string name;
            while (std::getline(list, name, ',')) names.push_back(name);
        }
        const auto wanted = [&](const std::string& prefix) {
            return std::any_of(names.begin(), names.end(),
                               [&](const std::string& s) { return s.compare(0, prefix.size(), prefix) == 0; });
        };

        // Inputs some algorithms take in their own format, converted untimed.
        strong_baselines::Csr csr;
        if (wanted("prim_csr")) csr = strong_baselines::build_csr(n, e, m);
        repo_adapters::TupleGraph tuples;
        if (wanted("repo_")) {
            tuples.reserve(m);
            for (const Edge& x : g.edges) tuples.emplace_back(x.from, x.to, x.cost, x.id);
        }
#ifdef FKKT_EXTERNAL_BASELINES
        external_baselines::PbbsInput* pbbs = wanted("pbbs_serial") ? external_baselines::pbbs_prepare(n, e, m) : nullptr;
        external_baselines::ParlayInput* parlay = wanted("parlay_filter") ? external_baselines::parlay_prepare(n, e, m) : nullptr;
        if (pbbs || parlay)
            for (const Edge& x : g.edges)
                if (x.cost < 0 || x.cost >= (1 << 24))
                    throw std::runtime_error("external baselines store float weights: use weights in [0, 2^24)");
#endif

        fkkt::Params core_only = o.params;
        core_only.dense_ratio = 1e300;
        fkkt::Params no_reserve = o.params;
        no_reserve.reserve = false;
        fkkt::Params sampling = o.params;  // the literal KKT step after every light phase
        sampling.sample_mode = 1;
        sampling.good_cross = 0.0;
        sampling.direct_cross = 2.0;
        sampling.reserve = false;

        std::vector<Algorithm> algorithms;
        for (const std::string& name : names) {
            using namespace strong_baselines;
            if (name == "fkkt") algorithms.push_back({name, timed([&] { return fkkt::minimum_spanning_forest(n, e, m, o.params); })});
            else if (name == "fkkt_core") algorithms.push_back({name, timed([&, core_only] { return fkkt::minimum_spanning_forest(n, e, m, core_only); })});
            else if (name == "fkkt_noreserve") algorithms.push_back({name, timed([&, no_reserve] { return fkkt::minimum_spanning_forest(n, e, m, no_reserve); })});
            else if (name == "fkkt_sampling") algorithms.push_back({name, timed([&, sampling] { return fkkt::minimum_spanning_forest(n, e, m, sampling); })});
            else if (name == "kruskal_std") algorithms.push_back({name, timed([&] { return kruskal_std(n, e, m); })});
            else if (name == "kruskal_radix") algorithms.push_back({name, timed([&] { return kruskal_radix(n, e, m); })});
            else if (name == "filter_kruskal") algorithms.push_back({name, timed([&] { return filter_kruskal(n, e, m, 1000, false); })});
            else if (name == "filter_kruskal_radix") algorithms.push_back({name, timed([&] { return filter_kruskal(n, e, m, 16384, true); })});
            else if (name == "prim") algorithms.push_back({name, timed([&] { return prim(n, e, m); })});
            else if (name == "prim_csr") algorithms.push_back({name, timed([&] { return prim_csr(csr); })});
            else if (name == "boruvka") algorithms.push_back({name, timed([&] { return boruvka_compact(n, e, m); })});
            else if (name == "repo_kkt") algorithms.push_back({name, [&](std::vector<int>& ids) { return repo_adapters::kkt(tuples, n, static_cast<unsigned int>(o.seed), ids); }});
            else if (name == "repo_kruskal") algorithms.push_back({name, [&](std::vector<int>& ids) { return repo_adapters::kruskal(tuples, n, ids); }});
            else if (name == "repo_prim") algorithms.push_back({name, [&](std::vector<int>& ids) { return repo_adapters::prim(tuples, n, ids); }});
            else if (name == "repo_boruvka") algorithms.push_back({name, [&](std::vector<int>& ids) { return repo_adapters::boruvka(tuples, n, ids); }});
#ifdef FKKT_EXTERNAL_BASELINES
            else if (name == "pbbs_serial") algorithms.push_back({name, timed([&] { return external_baselines::pbbs_serial_mst(pbbs); })});
            else if (name == "parlay_filter") algorithms.push_back({name, timed([&] { return external_baselines::parlay_filter_kruskal(parlay); })});
#else
            else if (name == "pbbs_serial" || name == "parlay_filter")
                throw std::runtime_error(name + " needs the external build: make fkkt-bench-external");
#endif
            else throw std::runtime_error("unknown algorithm: " + name);
        }

        const Check reference = check_forest(g, strong_baselines::kruskal_radix(n, e, m), "reference");

        std::vector<std::vector<double>> times(algorithms.size());
        std::vector<int> ids;
        for (int rep = 0; rep < o.reps; ++rep) {
            for (std::size_t slot = 0; slot < algorithms.size(); ++slot) {
                const std::size_t a = (slot + static_cast<std::size_t>(rep)) % algorithms.size();
                const double seconds = algorithms[a].run(ids);
                const Check c = check_forest(g, ids, algorithms[a].name);
                if (c.edges != reference.edges || c.weight != reference.weight)
                    throw std::runtime_error(algorithms[a].name + ": not a minimum spanning forest (edges " +
                                             std::to_string(c.edges) + " vs " + std::to_string(reference.edges) + ", weight " +
                                             std::to_string(c.weight) + " vs " + std::to_string(reference.weight) + ")");
                times[a].push_back(seconds);
            }
        }

        const std::string label = !o.label.empty() ? o.label : (o.family == "fixture" ? "fixture:" + o.fixture : o.family);
        const std::string weights = o.family == "fixture" ? "fixture" : o.weights;
        const std::string order = o.family == "fixture" ? "fixture" : o.order;
        if (!o.csv.empty()) {
            const bool fresh = !std::ifstream(o.csv).good();
            std::ofstream out(o.csv, std::ios::app);
            if (!out) throw std::runtime_error("cannot write " + o.csv);
            if (fresh) out << "label,family,weights,order,n,m,forest_edges,seed,algorithm,repetition,elapsed_ns\n";
            for (std::size_t a = 0; a < algorithms.size(); ++a)
                for (std::size_t r = 0; r < times[a].size(); ++r)
                    out << label << ',' << o.family << ',' << weights << ',' << order << ',' << n << ',' << m << ','
                        << reference.edges << ',' << o.seed << ',' << algorithms[a].name << ',' << r << ','
                        << static_cast<std::int64_t>(times[a][r] * 1e9) << '\n';
        }

        std::cout << label << "  n=" << n << " m=" << m << " m/n=" << static_cast<double>(m) / n << " weights=" << weights
                  << " order=" << order << " forest_edges=" << reference.edges << " (generated in " << build_seconds << " s)\n";
        const auto median = [](std::vector<double> t) {
            std::sort(t.begin(), t.end());
            return t[t.size() / 2];
        };
        double fkkt_median = 0;
        for (std::size_t a = 0; a < algorithms.size(); ++a)
            if (algorithms[a].name == "fkkt") fkkt_median = median(times[a]);
        for (std::size_t a = 0; a < algorithms.size(); ++a) {
            const double med = median(times[a]);
            std::printf("  %-22s median %10.3f ms   min %10.3f ms   %8.2f ns/edge", algorithms[a].name.c_str(), med * 1e3,
                        *std::min_element(times[a].begin(), times[a].end()) * 1e3, med * 1e9 / static_cast<double>(m));
            if (fkkt_median > 0 && algorithms[a].name != "fkkt") std::printf("   %6.2fx fkkt", med / fkkt_median);
            std::printf("\n");
        }

        if (o.stats) {
            fkkt::Stats s;
#ifdef FKKT_PROFILE
            fkkt::detail::core_profile() = fkkt::detail::CoreProfile();
#endif
            fkkt::minimum_spanning_forest(n, e, m, o.params, &s);
            std::cout << "  fkkt stats: calls=" << s.calls << " filter_rounds=" << s.dense_calls << " depth=" << s.max_depth
                      << " light=" << s.light_edges << " reserve=" << s.reserve_edges << " (kept " << s.reserve_survivors
                      << ", finished " << s.reserve_finished << ") core_edges=" << s.core_edges << " heavy=" << s.heavy_scanned
                      << " giant_hits=" << s.giant_hits << " component_hits=" << s.component_hits << " label_hits=" << s.label_hits
                      << " survivors=" << s.survivors << " sampled=" << s.sampled << " direct_finishes=" << s.direct_finishes
                      << " sorted_input=" << s.sorted_inputs << '\n';
            std::printf("  fkkt phases (ms): pilot %.2f select %.2f core %.2f reserve %.2f label %.2f sample %.2f filter %.2f residual %.2f\n",
                        s.t_pilot * 1e3, s.t_select * 1e3, s.t_core * 1e3, s.t_reserve * 1e3, s.t_label * 1e3, s.t_sample * 1e3,
                        s.t_filter * 1e3, s.t_residual * 1e3);
#ifdef FKKT_PROFILE
            const auto& c = fkkt::detail::core_profile();
            std::printf("  fkkt core (ms): probe %.2f | direct route: %llu edges, sort %.2f unite %.2f (%llu unions) | "
                        "filter route: %llu edges -> %llu, filter %.2f sort %.2f unite %.2f (%llu unions)\n",
                        c.probe * 1e3, static_cast<unsigned long long>(c.direct_edges), c.sort_direct * 1e3, c.unite_direct * 1e3,
                        static_cast<unsigned long long>(c.unions_direct), static_cast<unsigned long long>(c.filter_edges),
                        static_cast<unsigned long long>(c.filter_survivors), c.filter * 1e3, c.sort_filtered * 1e3,
                        c.unite_filtered * 1e3, static_cast<unsigned long long>(c.unions_filtered));
#endif
        }
#ifdef FKKT_EXTERNAL_BASELINES
        external_baselines::pbbs_release(pbbs);
        external_baselines::parlay_release(parlay);
#endif
    } catch (const std::exception& error) {
        std::cerr << "fkkt_bench: " << error.what() << '\n';
        return 1;
    }
    return 0;
}
