#ifndef BENCHMARK_FKKT_GRAPHS_HPP
#define BENCHMARK_FKKT_GRAPHS_HPP

// Fast seeded graph generators for the Filter-KKT study. Unlike the certified
// fixtures elsewhere in this directory they scale to hundreds of millions of
// edges, may contain parallel edges, and need not have distinct weights.

#include "common/edge.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <numeric>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace fkkt_graphs {

struct Rng {
    std::uint64_t state;
    explicit Rng(std::uint64_t seed) : state(seed * 0x9E3779B97F4A7C15ull + 0x1234567ull) {}
    std::uint64_t next() {
        std::uint64_t z = (state += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return z ^ (z >> 31);
    }
    std::uint32_t below(std::uint32_t bound) {
        return static_cast<std::uint32_t>((static_cast<std::uint64_t>(static_cast<std::uint32_t>(next())) * bound) >> 32);
    }
    double unit() { return static_cast<double>(next() >> 11) * (1.0 / 9007199254740992.0); }
};

struct Graph {
    int n = 0;
    std::vector<Edge> edges;
    std::string name;
};

inline void add(Graph& g, int u, int v, int w = 0) {
    g.edges.emplace_back(u, v, w, static_cast<int>(g.edges.size()));
}

// ---- topologies -----------------------------------------------------------

inline Graph gnm(int n, std::int64_t m, Rng& rng) {
    Graph g;
    g.n = n;
    g.edges.reserve(static_cast<std::size_t>(m));
    for (std::int64_t i = 0; i < m; ++i) {
        const int u = static_cast<int>(rng.below(static_cast<std::uint32_t>(n)));
        int v = static_cast<int>(rng.below(static_cast<std::uint32_t>(n - 1)));
        if (v >= u) ++v;
        add(g, u, v);
    }
    return g;
}

inline Graph grid2d(int side, bool diagonals) {
    Graph g;
    g.n = side * side;
    for (int r = 0; r < side; ++r)
        for (int c = 0; c < side; ++c) {
            const int x = r * side + c;
            if (c + 1 < side) add(g, x, x + 1);
            if (r + 1 < side) add(g, x, x + side);
            if (diagonals && r + 1 < side) {
                if (c + 1 < side) add(g, x, x + side + 1);
                if (c > 0) add(g, x, x + side - 1);
            }
        }
    return g;
}

// Recursive-matrix (Graph500 parameters) power-law graph on 2^scale vertices.
inline Graph rmat(int scale, std::int64_t m, Rng& rng) {
    Graph g;
    g.n = 1 << scale;
    g.edges.reserve(static_cast<std::size_t>(m));
    while (static_cast<std::int64_t>(g.edges.size()) < m) {
        int u = 0, v = 0;
        for (int bit = 0; bit < scale; ++bit) {
            const double r = rng.unit();
            const int quadrant = r < 0.57 ? 0 : (r < 0.76 ? 1 : (r < 0.95 ? 2 : 3));
            u = (u << 1) | (quadrant >> 1);
            v = (v << 1) | (quadrant & 1);
        }
        if (u != v) add(g, u, v);
    }
    return g;
}

// k-nearest-neighbour graph of points in the unit square; weights are scaled
// squared distances. `clusters > 0` draws half the points from Gaussian blobs
// whose widths span two orders of magnitude (strongly non-uniform density).
inline Graph knn(int n, int k, int clusters, Rng& rng) {
    std::vector<double> px(n), py(n);
    for (int i = 0; i < n; ++i) {
        px[i] = rng.unit();
        py[i] = rng.unit();
    }
    if (clusters > 0) {
        std::vector<double> cx(clusters), cy(clusters), cs(clusters);
        for (int c = 0; c < clusters; ++c) {
            cx[c] = rng.unit();
            cy[c] = rng.unit();
            cs[c] = 0.0005 * std::pow(100.0, rng.unit());
        }
        for (int i = 0; i < n; i += 2) {
            const int c = static_cast<int>(rng.below(static_cast<std::uint32_t>(clusters)));
            const double radius = cs[c] * std::sqrt(-2.0 * std::log(1.0 - rng.unit()));
            const double angle = 6.283185307179586 * rng.unit();
            px[i] = std::min(0.999999, std::max(0.0, cx[c] + radius * std::cos(angle)));
            py[i] = std::min(0.999999, std::max(0.0, cy[c] + radius * std::sin(angle)));
        }
    }
    const int cells = std::max(1, static_cast<int>(std::sqrt(n / 2.0)));
    std::vector<int> head(static_cast<std::size_t>(cells) * cells + 1, 0), order(n);
    const auto cell_of = [&](int i) {
        return std::min(cells - 1, static_cast<int>(py[i] * cells)) * cells + std::min(cells - 1, static_cast<int>(px[i] * cells));
    };
    for (int i = 0; i < n; ++i) ++head[cell_of(i) + 1];
    for (std::size_t c = 0; c + 1 < head.size(); ++c) head[c + 1] += head[c];
    {
        std::vector<int> fill(head.begin(), head.end() - 1);
        for (int i = 0; i < n; ++i) order[fill[cell_of(i)]++] = i;
    }
    std::vector<int> nearest(static_cast<std::size_t>(n) * k, -1);
    std::vector<double> dist(static_cast<std::size_t>(n) * k, 1e300);
    std::vector<std::pair<double, int>> candidates;
    for (int i = 0; i < n; ++i) {
        const int cxi = std::min(cells - 1, static_cast<int>(px[i] * cells));
        const int cyi = std::min(cells - 1, static_cast<int>(py[i] * cells));
        candidates.clear();
        for (int ring = 0; ring < cells; ++ring) {
            for (int y = cyi - ring; y <= cyi + ring; ++y) {
                if (y < 0 || y >= cells) continue;
                const bool edge_row = y == cyi - ring || y == cyi + ring;
                for (int x = cxi - ring; x <= cxi + ring; x += edge_row ? 1 : 2 * ring) {
                    if (x < 0 || x >= cells) {
                        if (!edge_row && ring == 0) break;
                        continue;
                    }
                    for (int s = head[y * cells + x]; s < head[y * cells + x + 1]; ++s) {
                        const int j = order[s];
                        if (j == i) continue;
                        const double dx = px[i] - px[j], dy = py[i] - py[j];
                        candidates.emplace_back(dx * dx + dy * dy, j);
                    }
                    if (ring == 0) break;
                }
            }
            if (static_cast<int>(candidates.size()) >= k) {
                std::nth_element(candidates.begin(), candidates.begin() + (k - 1), candidates.end());
                const double reach = static_cast<double>(ring) / cells;  // everything within this distance was seen
                if (candidates[k - 1].first <= reach * reach) break;
            }
        }
        const int take = std::min<int>(k, static_cast<int>(candidates.size()));
        std::partial_sort(candidates.begin(), candidates.begin() + take, candidates.end());
        for (int t = 0; t < take; ++t) {
            nearest[static_cast<std::size_t>(i) * k + t] = candidates[t].second;
            dist[static_cast<std::size_t>(i) * k + t] = candidates[t].first;
        }
    }
    double longest = 0;
    for (double d : dist)
        if (d < 1e299) longest = std::max(longest, d);
    Graph g;
    g.n = n;
    g.edges.reserve(static_cast<std::size_t>(n) * k);
    for (int i = 0; i < n; ++i)
        for (int t = 0; t < k; ++t) {
            const int j = nearest[static_cast<std::size_t>(i) * k + t];
            if (j < 0) continue;
            bool mutual = false;
            for (int s = 0; s < k; ++s) mutual |= nearest[static_cast<std::size_t>(j) * k + s] == i;
            if (mutual && j < i) continue;  // emitted from j's side
            const double scaled = dist[static_cast<std::size_t>(i) * k + t] / longest;
            add(g, i, j, 1 + static_cast<int>(scaled * 1073741822.0));
        }
    return g;
}

// DIMACS shortest-path challenge format: "a u v w" arcs, both directions listed.
inline Graph read_dimacs(const std::string& path) {
    std::ifstream in(path);
    if (!in) throw std::runtime_error("cannot open " + path);
    Graph g;
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        if (line[0] == 'p') {
            std::istringstream fields(line);
            std::string p, sp;
            std::int64_t arcs;
            fields >> p >> sp >> g.n >> arcs;
            g.edges.reserve(static_cast<std::size_t>(arcs / 2 + 1));
        } else if (line[0] == 'a') {
            const char* s = line.c_str() + 2;
            char* end;
            const long u = std::strtol(s, &end, 10);
            const long v = std::strtol(end, &end, 10);
            const long w = std::strtol(end, &end, 10);
            if (u < v) add(g, static_cast<int>(u - 1), static_cast<int>(v - 1), static_cast<int>(w));
        }
    }
    return g;
}

// ---- weights --------------------------------------------------------------

template <class T> void shuffle(std::vector<T>& values, Rng& rng) {
    for (std::size_t i = values.size(); i > 1; --i) std::swap(values[i - 1], values[rng.next() % i]);
}

// perm: distinct 1..m in random order.  u31: uniform 31-bit.  u24: uniform below 2^24
// (exact in a float).  small: 1..255.
// exp: heavy-tailed.  keep: leave as generated.
inline void assign_weights(Graph& g, const std::string& mode, Rng& rng) {
    const std::size_t m = g.edges.size();
    if (mode == "keep") return;
    if (mode == "perm") {
        std::vector<int> w(m);
        std::iota(w.begin(), w.end(), 1);
        shuffle(w, rng);
        for (std::size_t i = 0; i < m; ++i) g.edges[i].cost = w[i];
    } else if (mode == "u31") {
        for (auto& e : g.edges) e.cost = 1 + static_cast<int>(rng.below(0x7FFFFFF0u));
    } else if (mode == "u24") {
        for (auto& e : g.edges) e.cost = 1 + static_cast<int>(rng.below(0xFFFFFEu));
    } else if (mode == "small") {
        for (auto& e : g.edges) e.cost = 1 + static_cast<int>(rng.below(255));
    } else if (mode == "exp") {
        for (auto& e : g.edges) e.cost = 1 + static_cast<int>(std::min(2.0e9, -std::log(1.0 - rng.unit()) * 5.0e7));
    } else if (mode == "vertexmax") {
        // Adversarial for threshold filters: an edge is as heavy as its later
        // endpoint, so light edges never form a giant component early.
        std::vector<int> level(g.n);
        std::iota(level.begin(), level.end(), 0);
        shuffle(level, rng);
        int bits = 1;
        while ((1 << bits) < g.n) ++bits;
        const int noise = std::max(1, 30 - bits);
        for (auto& e : g.edges)
            e.cost = 1 + ((std::max(level[e.from], level[e.to]) << noise) | static_cast<int>(rng.below(1u << noise)));
    } else if (mode == "position") {
        for (std::size_t i = 0; i < m; ++i) g.edges[i].cost = static_cast<int>(i) + 1;
    } else {
        throw std::runtime_error("unknown weight mode: " + mode);
    }
}

// ---- presentation order ----------------------------------------------------

inline void relabel_vertices(Graph& g, Rng& rng) {
    std::vector<int> label(g.n);
    std::iota(label.begin(), label.end(), 0);
    shuffle(label, rng);
    for (auto& e : g.edges) {
        e.from = label[e.from];
        e.to = label[e.to];
    }
}

inline void renumber_ids(Graph& g) {
    for (std::size_t i = 0; i < g.edges.size(); ++i) g.edges[i].id = static_cast<int>(i);
}

// shuffled | bysource (CSR-like) | byweight | byweightdesc | asis
inline void order_edges(Graph& g, const std::string& mode, Rng& rng) {
    if (mode == "asis") return;
    if (mode == "shuffled") shuffle(g.edges, rng);
    else if (mode == "bysource")
        std::sort(g.edges.begin(), g.edges.end(), [](const Edge& a, const Edge& b) {
            return std::min(a.from, a.to) != std::min(b.from, b.to) ? std::min(a.from, a.to) < std::min(b.from, b.to)
                                                                    : std::max(a.from, a.to) < std::max(b.from, b.to);
        });
    else if (mode == "byweight")
        std::sort(g.edges.begin(), g.edges.end(), [](const Edge& a, const Edge& b) { return a.cost < b.cost; });
    else if (mode == "byweightdesc")
        std::sort(g.edges.begin(), g.edges.end(), [](const Edge& a, const Edge& b) { return a.cost > b.cost; });
    else throw std::runtime_error("unknown edge order: " + mode);
    renumber_ids(g);
}

}  // namespace fkkt_graphs

#endif  // BENCHMARK_FKKT_GRAPHS_HPP
