#ifndef BENCHMARK_STRONG_BASELINES_HPP
#define BENCHMARK_STRONG_BASELINES_HPP

// Tuned reference MSF implementations for comparing against Filter-KKT.
// They share its record layout, union-find and radix sort, so measured
// differences come from the algorithms rather than from data structures.
// All accept any edge layout through the same accessor classes and return
// the ids of a minimum spanning forest.

#include "filter_kkt/filter_kkt.hpp"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <memory>
#include <vector>

namespace strong_baselines {

using fkkt::Rec;
using fkkt::UnionFind;

namespace detail {

template <class T, class A>
std::unique_ptr<Rec[]> to_records(const T* a, std::size_t m, std::uint32_t& lo, std::uint32_t& hi) {
    std::unique_ptr<Rec[]> r(new Rec[m > 0 ? m : 1]);
    lo = 0xFFFFFFFFu;
    hi = 0;
    for (std::size_t i = 0; i < m; ++i) {
        const std::uint32_t k = A::key(a[i]);
        r[i].key = k;
        r[i].u = A::u(a[i]);
        r[i].v = A::v(a[i]);
        r[i].id = A::id(a[i]);
        lo = std::min(lo, k);
        hi = std::max(hi, k);
    }
    return r;
}

inline void kruskal_sorted(UnionFind& uf, int& comps, const Rec* r, std::size_t m, std::vector<int>& out,
                           bool prefetch = false) {
    for (std::size_t i = 0; i < m && comps > 1; ++i) {
        if (prefetch && i + 16 < m) {
            uf.prefetch(r[i + 16].u);
            uf.prefetch(r[i + 16].v);
        }
        const int a = uf.find(r[i].u), b = uf.find(r[i].v);
        if (a == b) continue;
        uf.link(a, b);
        out.push_back(r[i].id);
        --comps;
    }
}

}  // namespace detail

// Textbook Kruskal: comparison sort of all edges, then union-find.
template <class T, class A = fkkt::FieldAccess<T>>
std::vector<int> kruskal_std(int n, const T* a, std::size_t m) {
    std::uint32_t lo, hi;
    auto r = detail::to_records<T, A>(a, m, lo, hi);
    std::sort(r.get(), r.get() + m, [](const Rec& x, const Rec& y) { return x.key < y.key; });
    std::vector<int> out;
    out.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    UnionFind uf(n);
    int comps = n;
    detail::kruskal_sorted(uf, comps, r.get(), m, out);
    return out;
}

// Kruskal with an LSD radix sort (balanced digits of up to 12 bits over the occupied key range).
// `prefetch` requests the union-find entries of the edge 16 positions ahead.
template <class T, class A = fkkt::FieldAccess<T>>
std::vector<int> kruskal_radix(int n, const T* a, std::size_t m, bool prefetch = false) {
    std::uint32_t lo, hi;
    auto r = detail::to_records<T, A>(a, m, lo, hi);
    std::unique_ptr<Rec[]> tmp(new Rec[m > 0 ? m : 1]);
    if (m > 1 && hi > lo) fkkt::detail::radix_sort(r.get(), m, tmp.get(), lo, fkkt::detail::bit_width(hi - lo));
    std::vector<int> out;
    out.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    UnionFind uf(n);
    int comps = n;
    detail::kruskal_sorted(uf, comps, r.get(), m, out, prefetch);
    return out;
}

// Filter-Kruskal (Osipov, Sanders, Singler 2009): quicksort-style partition
// around a sampled pivot, recurse on the light side, drop heavy edges whose
// endpoints are already connected, recurse on what is left.
namespace detail {

struct FilterKruskal {
    UnionFind& uf;
    int& comps;
    std::vector<int>& out;
    Rec* scratch;
    std::size_t threshold;
    bool radix_base;
    std::uint64_t rng;

    std::uint64_t next() {
        rng ^= rng << 13;
        rng ^= rng >> 7;
        rng ^= rng << 17;
        return rng;
    }

    void base(Rec* r, std::size_t m) {
        if (radix_base && m > 48) {
            std::uint32_t lo = 0xFFFFFFFFu, hi = 0;
            for (std::size_t i = 0; i < m; ++i) {
                lo = std::min(lo, r[i].key);
                hi = std::max(hi, r[i].key);
            }
            if (hi > lo) fkkt::detail::radix_sort(r, m, scratch, lo, fkkt::detail::bit_width(hi - lo));
        } else {
            std::sort(r, r + m, [](const Rec& x, const Rec& y) { return x.key < y.key; });
        }
        kruskal_sorted(uf, comps, r, m, out);
    }

    void run(Rec* r, std::size_t m) {
        if (m == 0 || comps <= 1) return;
        if (m <= threshold) {
            base(r, m);
            return;
        }
        // Median of a small random sample.
        std::uint32_t sample[63];
        const int s = m >= 4096 ? 63 : 15;
        for (int i = 0; i < s; ++i) sample[i] = r[next() % m].key;
        std::nth_element(sample, sample + s / 2, sample + s);
        const std::uint32_t pivot = sample[s / 2];
        // Partition: keys <= pivot to the left.
        std::size_t i = 0, j = m;
        while (i < j) {
            if (r[i].key <= pivot) ++i;
            else std::swap(r[i], r[--j]);
        }
        if (i == m) {  // pivot was the maximum: split off strictly smaller keys instead
            i = 0;
            j = m;
            while (i < j) {
                if (r[i].key < pivot) ++i;
                else std::swap(r[i], r[--j]);
            }
            if (i == 0) {  // all keys equal
                kruskal_sorted(uf, comps, r, m, out);
                return;
            }
        }
        run(r, i);
        if (comps <= 1) return;
        // Filter the heavy side.
        Rec* h = r + i;
        std::size_t c = 0;
        for (std::size_t k = 0; k < m - i; ++k) {
            const int a = uf.find(h[k].u), b = uf.find(h[k].v);
            if (a == b) continue;
            h[c].key = h[k].key;
            h[c].u = a;
            h[c].v = b;
            h[c].id = h[k].id;
            ++c;
        }
        run(h, c);
    }
};

}  // namespace detail

template <class T, class A = fkkt::FieldAccess<T>>
std::vector<int> filter_kruskal(int n, const T* a, std::size_t m, std::size_t threshold = 1000,
                                bool radix_base = false) {
    std::uint32_t lo, hi;
    auto r = detail::to_records<T, A>(a, m, lo, hi);
    std::unique_ptr<Rec[]> tmp(new Rec[radix_base ? (threshold > 0 ? threshold : 1) : 1]);
    std::vector<int> out;
    out.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    UnionFind uf(n);
    int comps = n;
    detail::FilterKruskal fk{uf, comps, out, tmp.get(), threshold, radix_base, 0x2545F4914F6CDD1Dull};
    fk.run(r.get(), m);
    return out;
}

// Compressed sparse row adjacency used by Prim.
struct Csr {
    struct Arc {
        std::int32_t to;
        std::uint32_t key;
        std::int32_t id;
    };
    int n = 0;
    std::unique_ptr<std::uint32_t[]> offset;
    std::unique_ptr<Arc[]> arcs;
};

template <class T, class A = fkkt::FieldAccess<T>>
Csr build_csr(int n, const T* a, std::size_t m) {
    Csr g;
    g.n = n;
    g.offset.reset(new std::uint32_t[static_cast<std::size_t>(n) + 2]);
    std::memset(g.offset.get(), 0, sizeof(std::uint32_t) * (static_cast<std::size_t>(n) + 2));
    for (std::size_t i = 0; i < m; ++i) {
        ++g.offset[A::u(a[i]) + 2];
        ++g.offset[A::v(a[i]) + 2];
    }
    for (int x = 0; x < n; ++x) g.offset[x + 2] += g.offset[x + 1];
    g.arcs.reset(new Csr::Arc[2 * m + 1]);
    for (std::size_t i = 0; i < m; ++i) {
        const int u = A::u(a[i]), v = A::v(a[i]);
        const std::uint32_t k = A::key(a[i]);
        const int id = A::id(a[i]);
        g.arcs[g.offset[u + 1]++] = Csr::Arc{v, k, id};
        g.arcs[g.offset[v + 1]++] = Csr::Arc{u, k, id};
    }
    return g;  // offset[x]..offset[x+1] now delimits x's arcs
}

// Jarnik-Prim with an indexed 4-ary heap (decrease-key in place).
inline std::vector<int> prim_csr(const Csr& g) {
    const int n = g.n;
    struct Item {
        std::uint32_t key;
        std::int32_t vertex;
    };
    std::vector<int> out;
    out.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    constexpr std::int32_t kUnseen = -1, kDone = -2;
    std::unique_ptr<std::int32_t[]> where(new std::int32_t[static_cast<std::size_t>(n) + 1]);
    std::unique_ptr<std::int32_t[]> via(new std::int32_t[static_cast<std::size_t>(n) + 1]);
    std::unique_ptr<Item[]> heap(new Item[static_cast<std::size_t>(n) + 1]);
    for (int x = 0; x < n; ++x) where[x] = kUnseen;
    std::size_t size = 0;
    const auto sift_up = [&](std::size_t i, Item item) {
        while (i > 0) {
            const std::size_t parent = (i - 1) >> 2;
            if (heap[parent].key <= item.key) break;
            heap[i] = heap[parent];
            where[heap[i].vertex] = static_cast<std::int32_t>(i);
            i = parent;
        }
        heap[i] = item;
        where[item.vertex] = static_cast<std::int32_t>(i);
    };
    const auto pop = [&]() {
        const Item top = heap[0];
        const Item last = heap[--size];
        std::size_t i = 0;
        for (;;) {
            const std::size_t first = 4 * i + 1;
            if (first >= size) break;
            std::size_t best = first;
            const std::size_t end = std::min(size, first + 4);
            for (std::size_t c = first + 1; c < end; ++c)
                if (heap[c].key < heap[best].key) best = c;
            if (heap[best].key >= last.key) break;
            heap[i] = heap[best];
            where[heap[i].vertex] = static_cast<std::int32_t>(i);
            i = best;
        }
        if (size > 0) {
            heap[i] = last;
            where[last.vertex] = static_cast<std::int32_t>(i);
        }
        return top;
    };
    for (int start = 0; start < n; ++start) {
        if (where[start] != kUnseen) continue;
        where[start] = kDone;
        int x = start;
        for (;;) {
            const std::uint32_t begin = g.offset[x], end = g.offset[x + 1];
            for (std::uint32_t e = begin; e < end; ++e) {
                const Csr::Arc arc = g.arcs[e];
                const std::int32_t w = where[arc.to];
                if (w == kDone) continue;
                if (w == kUnseen) {
                    via[arc.to] = arc.id;
                    sift_up(size++, Item{arc.key, arc.to});
                } else if (arc.key < heap[w].key) {
                    via[arc.to] = arc.id;
                    sift_up(static_cast<std::size_t>(w), Item{arc.key, arc.to});
                }
            }
            if (size == 0) break;
            const Item top = pop();
            x = top.vertex;
            where[x] = kDone;
            out.push_back(via[x]);
        }
    }
    return out;
}

template <class T, class A = fkkt::FieldAccess<T>>
std::vector<int> prim(int n, const T* a, std::size_t m) {
    const Csr g = build_csr<T, A>(n, a, m);
    return prim_csr(g);
}

// Boruvka with explicit contraction: every round relabels the surviving edges
// by component and drops the ones that became self-loops.
template <class T, class A = fkkt::FieldAccess<T>>
std::vector<int> boruvka_compact(int n, const T* a, std::size_t m) {
    std::uint32_t lo, hi;
    auto r = detail::to_records<T, A>(a, m, lo, hi);
    std::vector<int> out;
    out.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    std::size_t live = 0;
    for (std::size_t i = 0; i < m; ++i)
        if (r[i].u != r[i].v) r[live++] = r[i];
    int vertices = n;
    constexpr std::uint64_t kNone = ~std::uint64_t{0};
    std::unique_ptr<std::uint64_t[]> best(new std::uint64_t[static_cast<std::size_t>(n) + 1]);
    std::unique_ptr<std::int32_t[]> parent(new std::int32_t[static_cast<std::size_t>(n) + 1]);
    while (live > 0) {
        for (int x = 0; x < vertices; ++x) best[x] = kNone;
        for (std::size_t i = 0; i < live; ++i) {
            const std::uint64_t cand = (static_cast<std::uint64_t>(r[i].key) << 32) | static_cast<std::uint32_t>(i);
            if (cand < best[r[i].u]) best[r[i].u] = cand;
            if (cand < best[r[i].v]) best[r[i].v] = cand;
        }
        for (int x = 0; x < vertices; ++x) {
            if (best[x] == kNone) {
                parent[x] = x;
                continue;
            }
            const Rec& e = r[static_cast<std::uint32_t>(best[x])];
            const int other = e.u == x ? e.v : e.u;
            parent[x] = other;
        }
        for (int x = 0; x < vertices; ++x) {
            if (best[x] == kNone) continue;
            const int other = parent[x];
            if (parent[other] == x && best[other] == best[x]) {  // mutual choice: keep one root
                if (x < other) {
                    out.push_back(r[static_cast<std::uint32_t>(best[x])].id);
                } else {
                    continue;
                }
            } else {
                out.push_back(r[static_cast<std::uint32_t>(best[x])].id);
            }
        }
        for (int x = 0; x < vertices; ++x) {
            const int other = parent[x];
            if (other != x && parent[other] == x && x < other) parent[x] = x;  // break the 2-cycle
        }
        // Pointer jumping to roots, then dense renumbering.
        for (int x = 0; x < vertices; ++x) {
            int root = x;
            while (parent[root] != root) root = parent[root];
            int y = x;
            while (parent[y] != root) {
                const int next = parent[y];
                parent[y] = root;
                y = next;
            }
        }
        int next_id = 0;
        for (int x = 0; x < vertices; ++x)
            if (parent[x] == x) best[x] = static_cast<std::uint64_t>(next_id++);
        std::size_t kept = 0;
        for (std::size_t i = 0; i < live; ++i) {
            const int cu = static_cast<int>(best[parent[r[i].u]]), cv = static_cast<int>(best[parent[r[i].v]]);
            if (cu == cv) continue;
            r[kept].key = r[i].key;
            r[kept].u = cu;
            r[kept].v = cv;
            r[kept].id = r[i].id;
            ++kept;
        }
        live = kept;
        vertices = next_id;
    }
    return out;
}

}  // namespace strong_baselines

#endif  // BENCHMARK_STRONG_BASELINES_HPP
