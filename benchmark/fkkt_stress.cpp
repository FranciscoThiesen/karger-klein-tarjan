// Randomized correctness stress for Filter-KKT.
//
// Small and medium graphs across topologies, weight distributions (including
// heavy ties and negative weights), self-loops, parallel edges, isolated
// vertices and disconnected inputs. Each result must be a spanning forest
// with the same component count and total weight as a plain sorted Kruskal;
// when weights are distinct the edge sets must be identical. Thresholds are
// lowered so that every code path (reserve band, sampling, labels, recursion,
// core fallback) runs on small inputs.
#include "common/edge.hpp"
#include "filter_kkt/filter_kkt.hpp"
#include "fkkt_graphs.hpp"

#include <algorithm>
#include <cstdint>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct Reference {
    std::vector<int> ids;
    std::int64_t weight = 0;
};

Reference kruskal_reference(int n, const std::vector<Edge>& edges) {
    std::vector<int> order(edges.size());
    for (std::size_t i = 0; i < order.size(); ++i) order[i] = static_cast<int>(i);
    std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return edges[a].cost < edges[b].cost; });
    std::vector<int> parent(n);
    for (int i = 0; i < n; ++i) parent[i] = i;
    const auto find = [&](int x) {
        while (parent[x] != x) x = parent[x] = parent[parent[x]];
        return x;
    };
    Reference r;
    for (int i : order) {
        const int a = find(edges[i].from), b = find(edges[i].to);
        if (a == b) continue;
        parent[a] = b;
        r.ids.push_back(edges[i].id);
        r.weight += edges[i].cost;
    }
    return r;
}

void check(const fkkt_graphs::Graph& g, const fkkt::Params& params, const std::string& what, bool distinct,
           fkkt::Stats& total) {
    const Reference ref = kruskal_reference(g.n, g.edges);
    fkkt::Stats st;
    const std::vector<int> got = fkkt::minimum_spanning_forest(g.n, g.edges.data(), g.edges.size(), params, &st);
    total.dense_calls += st.dense_calls;
    total.sampled_calls += st.sampled_calls;
    total.label_hits += st.label_hits;
    total.reserve_finished += st.reserve_finished;
    total.reserve_edges += st.reserve_edges;
    total.survivors += st.survivors;
    total.direct_finishes += st.direct_finishes;
    total.sorted_inputs += st.sorted_inputs;
    std::vector<int> parent(g.n);
    for (int i = 0; i < g.n; ++i) parent[i] = i;
    const auto find = [&](int x) {
        while (parent[x] != x) x = parent[x] = parent[parent[x]];
        return x;
    };
    std::int64_t weight = 0;
    for (int id : got) {
        if (id < 0 || static_cast<std::size_t>(id) >= g.edges.size()) throw std::runtime_error(what + ": bad id");
        const Edge& e = g.edges[static_cast<std::size_t>(id)];
        const int a = find(e.from), b = find(e.to);
        if (a == b) throw std::runtime_error(what + ": cycle in result");
        parent[a] = b;
        weight += e.cost;
    }
    if (got.size() != ref.ids.size())
        throw std::runtime_error(what + ": forest has " + std::to_string(got.size()) + " edges, expected " +
                                 std::to_string(ref.ids.size()));
    if (weight != ref.weight)
        throw std::runtime_error(what + ": weight " + std::to_string(weight) + ", expected " + std::to_string(ref.weight));
    if (distinct) {
        std::vector<int> a(got), b(ref.ids);
        std::sort(a.begin(), a.end());
        std::sort(b.begin(), b.end());
        if (a != b) throw std::runtime_error(what + ": edge set differs on distinct weights");
    }
}

}  // namespace

int main(int argc, char** argv) {
    const int rounds = argc > 1 ? std::atoi(argv[1]) : 400;
    fkkt::Stats total;
    std::uint64_t cases = 0;
    try {
        for (int round = 0; round < rounds; ++round) {
            fkkt_graphs::Rng rng(1000 + static_cast<std::uint64_t>(round));
            const int n = 2 + static_cast<int>(rng.below(round % 7 == 0 ? 6000 : 400));
            const double ratio = std::vector<double>{0.3, 0.9, 1.5, 3, 6, 12, 40, 150}[rng.below(8)];
            fkkt_graphs::Graph g;
            const std::uint32_t shape = rng.below(6);
            if (shape == 0) {
                const int side = std::max(2, static_cast<int>(std::sqrt(static_cast<double>(n))));
                g = fkkt_graphs::grid2d(side, rng.below(2) == 1);
            } else if (shape == 1) {
                int scale = 1;
                while ((1 << scale) < n) ++scale;
                g = fkkt_graphs::rmat(scale, static_cast<std::int64_t>(ratio * (1 << scale)) + 1, rng);
            } else if (shape == 2 && n >= 20) {
                g = fkkt_graphs::knn(n, 2 + static_cast<int>(rng.below(12)), rng.below(2) ? 5 : 0, rng);
            } else {
                g = fkkt_graphs::gnm(n, static_cast<std::int64_t>(ratio * n) + 1, rng);
            }
            // Structure the generators never produce: self-loops, two halves, isolated tail.
            if (rng.below(4) == 0)
                for (int i = 0; i < 5; ++i) {
                    const int x = static_cast<int>(rng.below(static_cast<std::uint32_t>(g.n)));
                    fkkt_graphs::add(g, x, x);
                }
            if (rng.below(4) == 0) {
                const int half = g.n;
                const std::size_t count = g.edges.size();
                for (std::size_t i = 0; i < count; ++i) fkkt_graphs::add(g, g.edges[i].from + half, g.edges[i].to + half);
                g.n = 2 * half + 3;
            }
            const bool knn_weights = shape == 2 && n >= 20 && rng.below(2) == 0;
            for (const char* weights : {"perm", "u31", "small", "exp", "vertexmax", "position", "negative", "unit"}) {
                fkkt_graphs::Graph h = g;
                const std::string mode = weights;
                if (mode == "negative") {
                    for (auto& e : h.edges) e.cost = static_cast<int>(rng.next() % 4000001) - 2000000;
                    if (!h.edges.empty()) {
                        h.edges[0].cost = 2147483647;
                        h.edges[h.edges.size() / 2].cost = -2147483647 - 1;
                    }
                } else if (mode == "unit") {
                    for (auto& e : h.edges) e.cost = 7;
                } else if (!(knn_weights && mode == "perm")) {
                    fkkt_graphs::assign_weights(h, mode, rng);
                }
                const std::string order = std::vector<std::string>{"shuffled", "bysource", "byweight", "byweightdesc"}[rng.below(4)];
                fkkt_graphs::order_edges(h, order, rng);
                fkkt_graphs::renumber_ids(h);
                for (int config = 0; config < 4; ++config) {
                    fkkt::Params p;
                    p.min_dense_edges = 64;
                    p.seed = rng.next();
                    p.detect_sorted = config % 2 == 0;  // sorted inputs must also survive the general paths
                    if (config == 0) {  // defaults with small-graph thresholds
                    } else if (config == 1) {  // sample whenever a round is not good, no reserve
                        p.sample_mode = 1;
                        p.good_cross = 0.02;
                        p.direct_cross = 2.0;
                        p.reserve = false;
                        p.dense_ratio = 1.5;
                        p.light_mult = 0.6;
                    } else if (config == 2) {  // reserve whenever possible, never sample
                        p.sample_mode = 0;
                        p.reserve_max_quantile = 0.95;
                        p.reserve_slack = 0.0;
                        p.dense_ratio = 2.0;
                        p.light_mult = 1.0;
                    } else {  // tiny light prefix: deep recursion and weak rounds
                        p.sample_mode = round % 3;
                        p.good_cross = 0.9;
                        p.direct_cross = 0.95;
                        p.dense_ratio = 1.1;
                        p.light_mult = 0.2;
                        p.reserve_max_quantile = 0.9;
                    }
                    check(h, p, std::string("round ") + std::to_string(round) + " " + mode + " " + order + " config " +
                                    std::to_string(config) + " n=" + std::to_string(h.n) + " m=" + std::to_string(h.edges.size()),
                          mode == "perm" && !knn_weights, total);
                    ++cases;
                }
            }
        }
    } catch (const std::exception& error) {
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
    std::cout << "ok: " << cases << " cases; dense calls " << total.dense_calls << ", sampled calls " << total.sampled_calls
              << ", label discards " << total.label_hits << ", reserve finishes " << total.reserve_finished
              << ", reserve edges " << total.reserve_edges << ", survivors " << total.survivors
              << ", direct finishes " << total.direct_finishes << ", sorted inputs " << total.sorted_inputs << '\n';
    return 0;
}
