#ifndef FILTER_KKT_HPP
#define FILTER_KKT_HPP

// Filter-KKT: a minimum spanning forest algorithm for edge lists with 32-bit
// integer weights. It keeps the outline of Karger-Klein-Tarjan
//
//     contract  ->  sample  ->  discard F-heavy edges  ->  recurse
//
// and realizes each step with the cheapest mechanism we could measure:
//
//   contract   Kruskal on the lightest ~2.25 n edges (found from a small pilot
//              sample of weights) instead of Boruvka steps. The union-find is
//              the contraction; no edge is relabeled.
//   sample     The sample is that light prefix: every light edge, no heavy
//              edge. Uniform sampling of the heavy edges, the literal KKT
//              step, is implemented and off by default; on every input we
//              measured it lost to the alternatives (docs/filter-kkt.md).
//   discard    One streaming pass over the heavy edges. An edge is dropped
//              when both endpoints lie in the same light component, usually
//              decided by two lookups in a one-bit-per-vertex table of the
//              largest component. No verification data structure is built.
//   recurse    On the survivors, relabeled by component. When a probe shows
//              the light forest left most heavy edges alive, the algorithm
//              instead keeps running Kruskal on the rest.
//
// Kruskal itself is a bucketed variant: one scatter by weight, then buckets in
// increasing order, each either filtered against the forest before sorting or
// sorted and merged directly, whichever a probe of the bucket favours. An
// input that already arrives in weight order (either direction) skips all of
// this and is scanned.
//
// Requirements: vertices are 0..n-1, fewer than 2^31 edges. Self-loops,
// parallel edges, equal weights and disconnected graphs are fine; the result
// is a minimum spanning forest. Header-only, single-threaded, C++17.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <memory>
#include <tuple>
#include <vector>

namespace fkkt {

struct Rec {
    std::uint32_t key;  // order-preserving image of the weight
    std::int32_t u, v;  // endpoints in the current vertex namespace
    std::int32_t id;    // caller's edge id, carried through every level
};

struct Params {
    double dense_ratio = 4.5;   // take the filter path when m > dense_ratio * n
    double light_mult = 2.25;   // the light prefix holds about light_mult * n edges
    std::size_t min_dense_edges = std::size_t{1} << 16;  // below this the filter path's fixed costs dominate
    // Reserve band: the next-lightest edges, up to about (ln(n)/2 + reserve_slack) * n
    // in total, are copied aside during the first pass. If the forest is
    // spanning once they are processed, the heavy edges are never read again.
    bool reserve = true;
    double reserve_slack = 2.0;
    double reserve_max_quantile = 0.5;      // only when the band is at most this share of the edges
    double reserve_straggler_limit = 0.02;  // skip the band when more than this * n components remain
    // After the light phase a probe estimates the fraction of heavy edges that
    // still cross components. Below good_cross the round worked: filter and
    // recurse. At or above direct_cross filtering would remove little: keep
    // running Kruskal on the rest. In between: filter once, then Kruskal.
    double good_cross = 0.3;
    double direct_cross = 0.6;
    // Uniform sampling of the heavy edges with spine labels as the F-heavy
    // test. 0 never; 1 whenever a round is not good; 2 when, in addition, the
    // crossing edges outnumber the components by sample_density.
    int sample_mode = 0;
    double sample_density = 64.0;
    int max_depth = 6;
    bool detect_sorted = true;  // an input already in weight order, either direction, is scanned as is
    std::uint64_t seed = 0x9E3779B97F4A7C15ull;
};

struct Stats {
    std::uint64_t calls = 0, dense_calls = 0, core_edges = 0;
    std::uint64_t light_edges = 0, reserve_edges = 0, reserve_survivors = 0, reserve_finished = 0;
    std::uint64_t heavy_scanned = 0, survivors = 0;
    std::uint64_t sampled = 0, sample_forest = 0, sampled_calls = 0;
    std::uint64_t giant_hits = 0, component_hits = 0, label_hits = 0, direct_finishes = 0, sorted_inputs = 0;
    int max_depth = 0;
    // Wall time of the top-level call's phases, in seconds.
    double t_pilot = 0, t_select = 0, t_core = 0, t_reserve = 0, t_label = 0, t_sample = 0, t_filter = 0,
           t_residual = 0;
};

// Union by size; a negative entry is a root holding minus its size.
class UnionFind {
public:
    explicit UnionFind(int n) : parent_(new std::int32_t[static_cast<std::size_t>(n > 0 ? n : 1)]) {
        std::memset(parent_.get(), 0xFF, sizeof(std::int32_t) * static_cast<std::size_t>(n > 0 ? n : 1));
    }
    // Path halving. For entries that are already cached.
    int find(int x) {
        std::int32_t* p = parent_.get();
        int px = p[x];
        if (px < 0) return x;
        for (;;) {
            const int gp = p[px];
            if (gp < 0) return px;
            p[x] = gp;
            x = gp;
            px = p[x];
            if (px < 0) return x;
        }
    }
    // Branch-free while x is at most two links from its root (the common case
    // once paths are compressed); leaves x pointing straight at the root. With
    // no data-dependent branch, lookups for different edges overlap in the
    // out-of-order window instead of waiting on each other's cache misses.
    int find_flat(int x) {
        std::int32_t* p = parent_.get();
        const int a = p[x];
        const int r1 = a < 0 ? x : a;
        const int b = p[r1];
        const int r2 = b < 0 ? r1 : b;
        if (__builtin_expect(p[r2] >= 0, 0)) return find_deep(x);
        // Compress only when x was two links away. Otherwise the store is
        // steered to a dummy: writing p[x] back unchanged would make the next
        // lookup of the same vertex wait on this store.
        std::int32_t sink;
        *(((a >= 0) & (a != r2)) ? p + x : &sink) = r2;
        return r2;
    }
    void prefetch(int x) const { __builtin_prefetch(parent_.get() + x); }
    // Prefetch the entry find_flat(x) reads second; x's own entry must be cached.
    void prefetch_second(int x) const {
        const std::int32_t* p = parent_.get();
        const int a = p[x];
        __builtin_prefetch(p + (a < 0 ? x : a));
    }
    // a and b are distinct roots; returns the surviving root. Branch-free:
    // which root is larger is a coin flip early on, and a mispredicted branch
    // here would stall every union.
    int link(int a, int b) {
        std::int32_t* p = parent_.get();
        const std::int32_t pa = p[a], pb = p[b];
        const bool swap = pa > pb;  // sizes are stored negated
        const int big = swap ? b : a, small = swap ? a : b;
        p[big] = pa + pb;
        p[small] = big;
        return big;
    }
    int size_of_root(int r) const { return -parent_[r]; }
    bool is_root(int x) const { return parent_[x] < 0; }
    const std::int32_t* data() const { return parent_.get(); }

private:
    int find_deep(int x) {
        std::int32_t* p = parent_.get();
        int r = x;
        while (p[r] >= 0) r = p[r];
        while (p[x] >= 0) {
            const int next = p[x];
            p[x] = r;
            x = next;
        }
        return r;
    }
    std::unique_ptr<std::int32_t[]> parent_;
};

// Edge accessors let the top-level passes read the caller's layout in place.
inline std::uint32_t key_of_weight(int w) { return static_cast<std::uint32_t>(w) ^ 0x80000000u; }

struct RecAccess {
    static std::uint32_t key(const Rec& e) { return e.key; }
    static int u(const Rec& e) { return e.u; }
    static int v(const Rec& e) { return e.v; }
    static int id(const Rec& e) { return e.id; }
};

// Any struct with int members from, to, cost, id (the repository's Edge).
template <class E>
struct FieldAccess {
    static std::uint32_t key(const E& e) { return key_of_weight(e.cost); }
    static int u(const E& e) { return e.from; }
    static int v(const E& e) { return e.to; }
    static int id(const E& e) { return e.id; }
};

// The repository's (from, to, cost, id) tuples.
struct TupleAccess {
    using T = std::tuple<int, int, int, int>;
    static std::uint32_t key(const T& e) { return key_of_weight(std::get<2>(e)); }
    static int u(const T& e) { return std::get<0>(e); }
    static int v(const T& e) { return std::get<1>(e); }
    static int id(const T& e) { return std::get<3>(e); }
};

namespace detail {

#ifdef FKKT_PROFILE
// Per-route accounting for the bucketed core. Analysis builds only; not thread-safe.
struct CoreProfile {
    double probe = 0, filter = 0, sort_filtered = 0, unite_filtered = 0, sort_direct = 0, unite_direct = 0;
    std::uint64_t direct_edges = 0, filter_edges = 0, filter_survivors = 0, unions_direct = 0, unions_filtered = 0;
};
inline CoreProfile& core_profile() {
    static CoreProfile profile;
    return profile;
}
inline double profile_now() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
#define FKKT_PROF_START() const double fkkt_prof_t0 = ::fkkt::detail::profile_now()
#define FKKT_PROF_STOP(slot) ::fkkt::detail::core_profile().slot += ::fkkt::detail::profile_now() - fkkt_prof_t0
#define FKKT_PROF_ADD(slot, value) ::fkkt::detail::core_profile().slot += (value)
#else
#define FKKT_PROF_START() ((void)0)
#define FKKT_PROF_STOP(slot) ((void)0)
#define FKKT_PROF_ADD(slot, value) ((void)0)
#endif

struct PhaseTimer {
    std::chrono::steady_clock::time_point last;
    bool on;
    explicit PhaseTimer(bool enabled) : on(enabled) {
        if (on) last = std::chrono::steady_clock::now();
    }
    void lap(double& slot) {
        if (!on) return;
        const auto now = std::chrono::steady_clock::now();
        slot += std::chrono::duration<double>(now - last).count();
        last = now;
    }
};

constexpr std::uint32_t kInf = 0xFFFFFFFFu;
constexpr std::size_t kSmall = 192;         // at most this many edges: filter, sort, union
constexpr std::size_t kTargetBucket = 1024; // aimed-for edges per bucket
constexpr int kMaxBucketBits = 10;          // at most 1024 buckets per scatter
constexpr std::size_t kBigBucket = 6144;    // more survivors than this are bucketed again
constexpr std::size_t kInsertion = 40;      // at most this many records: insertion sort
constexpr std::size_t kDirectMin = 96;      // buckets at least this large may skip the filter ...
constexpr double kDirectBelow = 0.5;        // ... when less than this fraction would be dropped
constexpr std::size_t kDirectSortMax = std::size_t{1} << 17;  // larger buckets are split, not sorted whole
constexpr std::size_t kUnitePrefetch = 8;
constexpr std::size_t kPilot = std::size_t{1} << 14;  // most weights sampled to place the thresholds
constexpr std::size_t kBlock = 4096;        // streaming loops reserve output space per block

inline int bit_width(std::uint32_t x) { return x == 0 ? 0 : 32 - __builtin_clz(x); }

inline std::uint64_t mix(std::uint64_t x) {
    x += 0x9E3779B97F4A7C15ull;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBull;
    return x ^ (x >> 31);
}

// ---------------------------------------------------------------- sorting

inline void insertion_sort(Rec* a, std::size_t n) {
    for (std::size_t i = 1; i < n; ++i) {
        const Rec x = a[i];
        std::size_t j = i;
        while (j > 0 && a[j - 1].key > x.key) {
            a[j] = a[j - 1];
            --j;
        }
        a[j] = x;
    }
}

// LSD radix sort on (key - base), whose values need `bits` bits. Digits are
// balanced (23 bits sort as 12+11, never 11+11+1): a pass whose digit takes
// only a couple of values serializes on its two counters and costs more than
// a full-width pass.
inline void radix_sort(Rec* a, std::size_t n, Rec* tmp, std::uint32_t base, int bits) {
    if (bits <= 0) return;
    const int widest = n >= 4096 ? 12 : 8;
    const int passes = (bits + widest - 1) / widest;
    const int digit = (bits + passes - 1) / passes;
    const std::uint32_t mask = (1u << digit) - 1;
    std::uint32_t count[4097];
    Rec* src = a;
    Rec* dst = tmp;
    for (int shift = 0; shift < bits; shift += digit) {
        std::memset(count, 0, sizeof(std::uint32_t) * (static_cast<std::size_t>(mask) + 2));
        for (std::size_t i = 0; i < n; ++i) ++count[(((src[i].key - base) >> shift) & mask) + 1];
        for (std::uint32_t d = 0; d < mask; ++d) count[d + 1] += count[d];
        for (std::size_t i = 0; i < n; ++i) dst[count[((src[i].key - base) >> shift) & mask]++] = src[i];
        std::swap(src, dst);
    }
    if (src != a) std::memcpy(a, src, n * sizeof(Rec));
}

// Sort a[0..n) by key; every key lies in [lo, hi]. tmp is scratch of size n.
inline void sort_recs(Rec* a, std::size_t n, Rec* tmp, std::uint32_t lo, std::uint32_t hi) {
    if (n < 2 || lo == hi) return;
    if (n <= kInsertion) insertion_sort(a, n);
    else radix_sort(a, n, tmp, lo, bit_width(hi - lo));
}

// ------------------------------------------------------- the bucketed core

// How far ahead the lookup loops prefetch union-find entries: one stage while
// the parent array fits the second-level cache, two stages (negative) beyond.
inline int prefetch_plan(int n) { return n > (1 << 21) ? -32 : 16; }

inline void prefetch_edge(const UnionFind& uf, const Rec* r, std::size_t j, std::size_t n, int plan) {
    const std::size_t d = static_cast<std::size_t>(plan < 0 ? -plan : plan);
    if (plan < 0) {
        if (j + 2 * d < n) {
            uf.prefetch(r[j + 2 * d].u);
            uf.prefetch(r[j + 2 * d].v);
        }
        if (j + d < n) {
            uf.prefetch_second(r[j + d].u);
            uf.prefetch_second(r[j + d].v);
        }
    } else if (j + d < n) {
        uf.prefetch(r[j + d].u);
        uf.prefetch(r[j + d].v);
    }
}

// Drop records whose endpoints are already connected; rewrite survivors with
// their current roots. dst may equal src. Reports the surviving key range.
// The forest does not change during the pass, so every lookup is independent
// of the others: the loop has no data-dependent branch and prefetches ahead.
inline std::size_t filter_roots(UnionFind& uf, const Rec* src, std::size_t n, Rec* dst, std::uint32_t& lo,
                                std::uint32_t& hi, int plan) {
    std::size_t c = 0;
    std::uint32_t mn = kInf, mx = 0;
    for (std::size_t j = 0; j < n; ++j) {
        prefetch_edge(uf, src, j, n, plan);
        const std::uint32_t k = src[j].key;
        const int id = src[j].id;
        const int ru = uf.find_flat(src[j].u), rv = uf.find_flat(src[j].v);
        dst[c].key = k;
        dst[c].u = ru;
        dst[c].v = rv;
        dst[c].id = id;
        const bool keep = ru != rv;
        c += keep;
        mn = keep ? std::min(mn, k) : mn;
        mx = keep ? std::max(mx, k) : mx;
    }
    lo = mn;
    hi = mx;
    return c;
}

// Kruskal over sorted records whose endpoints are roots found by the filter.
// A bucket touches more entries than the first-level cache holds, so they are
// requested again a few records ahead. Returns true when one component remains.
inline bool unite_sorted(UnionFind& uf, int& comps, const Rec* t, std::size_t c, std::vector<Rec>& out) {
    for (std::size_t j = 0; j < c; ++j) {
        if (j + kUnitePrefetch < c) {
            uf.prefetch(t[j + kUnitePrefetch].u);
            uf.prefetch(t[j + kUnitePrefetch].v);
        }
        const int a = uf.find(t[j].u), b = uf.find(t[j].v);
        if (a == b) continue;
        uf.link(a, b);
        out.push_back(t[j]);
        if (--comps == 1) return true;
    }
    return false;
}

// Kruskal over sorted records whose endpoints have not been looked up yet.
inline bool unite_sorted_cold(UnionFind& uf, int& comps, const Rec* t, std::size_t c, std::vector<Rec>& out,
                              int plan) {
    for (std::size_t j = 0; j < c; ++j) {
        prefetch_edge(uf, t, j, c, plan);
        const int a = uf.find_flat(t[j].u), b = uf.find_flat(t[j].v);
        if (a == b) continue;
        uf.link(a, b);
        out.push_back(t[j]);
        if (--comps == 1) return true;
    }
    return false;
}

// Estimate, from a few records, the fraction of a bucket whose endpoints are
// already connected. Read-only.
inline double dead_fraction(const UnionFind& uf, const Rec* s, std::size_t len) {
    constexpr std::size_t kProbes = 24;
    const std::int32_t* p = uf.data();
    const auto root = [p](int x) {
        while (p[x] >= 0) x = p[x];
        return x;
    };
    const std::size_t step = len / kProbes;
    std::size_t dead = 0;
    for (std::size_t i = 0; i < kProbes; ++i) dead += root(s[i * step].u) == root(s[i * step].v);
    return static_cast<double>(dead) / static_cast<double>(kProbes);
}

// Bucket geometry for m keys in [lo, hi]: bucket = (key - lo) >> shift.
inline void bucket_plan(std::size_t m, std::uint32_t lo, std::uint32_t hi, int& shift, std::uint32_t& buckets) {
    const std::uint32_t range = hi - lo;
    const int rbits = bit_width(range);
    int kb = bit_width(static_cast<std::uint32_t>(std::min<std::size_t>(m / kTargetBucket, 1u << 20)));
    kb = std::max(1, std::min(kb, kMaxBucketBits));
    kb = std::min(kb, rbits);
    shift = rbits - kb;
    buckets = (range >> shift) + 1;
}

inline bool core(UnionFind& uf, int& comps, Rec* a, std::size_t m, Rec* buf, std::vector<Rec>& out,
                 std::uint32_t lo, std::uint32_t hi, int plan);

// Visit buckets in increasing key order. `scratch` is either one buffer shared
// by all buckets or an array parallel to `buf`. Bucket b holds the keys from
// lo + (b << shift) up to the next bucket's first key (at most hi). Each
// bucket takes one of two routes, chosen by probing a few of its edges:
//   filter   most edges already close a cycle: look every edge up first
//            (independent lookups), then sort and unite the few survivors;
//   direct   few edges would be dropped: sort the whole bucket and run the
//            ordinary Kruskal loop, since a separate filter pass would only
//            repeat its lookups.
inline bool process_buckets(UnionFind& uf, int& comps, Rec* buf, const std::uint32_t* start, std::uint32_t buckets,
                            Rec* scratch, bool shared_scratch, std::vector<Rec>& out, int plan, std::uint32_t lo,
                            std::uint32_t hi, int shift) {
    for (std::uint32_t b = 0; b < buckets; ++b) {
        const std::size_t len = start[b + 1] - start[b];
        if (len == 0) continue;
        Rec* s = buf + start[b];
        Rec* t = shared_scratch ? scratch : scratch + start[b];
        bool direct = false;
        if (len >= kDirectMin) {
            FKKT_PROF_START();
            direct = dead_fraction(uf, s, len) < kDirectBelow;
            FKKT_PROF_STOP(probe);
        }
        if (direct) {
            const std::uint32_t base = lo + (b << shift);
            const std::uint32_t top = static_cast<std::uint32_t>(
                std::min<std::uint64_t>(hi, static_cast<std::uint64_t>(base) + ((std::uint64_t{1} << shift) - 1)));
            if (len > kDirectSortMax) {  // too large to commit to one route: split it again
                if (core(uf, comps, s, len, t, out, base, top, plan)) return true;
                continue;
            }
            FKKT_PROF_ADD(direct_edges, len);
            {
                FKKT_PROF_START();
                sort_recs(s, len, t, base, top);
                FKKT_PROF_STOP(sort_direct);
            }
            FKKT_PROF_START();
            const std::size_t before = out.size();
            const bool done = unite_sorted_cold(uf, comps, s, len, out, plan);
            FKKT_PROF_ADD(unions_direct, out.size() - before);
            FKKT_PROF_STOP(unite_direct);
            (void)before;
            if (done) return true;
            continue;
        }
        std::uint32_t mn, mx;
        std::size_t c;
        {
            FKKT_PROF_START();
            c = filter_roots(uf, s, len, t, mn, mx, plan);
            FKKT_PROF_STOP(filter);
        }
        FKKT_PROF_ADD(filter_edges, len);
        FKKT_PROF_ADD(filter_survivors, c);
        if (c == 0) continue;
        if (c > kBigBucket && mx > mn) {
            if (core(uf, comps, t, c, s, out, mn, mx, plan)) return true;
            continue;
        }
        if (c > 1) {
            FKKT_PROF_START();
            sort_recs(t, c, s, mn, mx);
            FKKT_PROF_STOP(sort_filtered);
        }
        FKKT_PROF_START();
        const std::size_t before = out.size();
        const bool done = unite_sorted(uf, comps, t, c, out);
        FKKT_PROF_ADD(unions_filtered, out.size() - before);
        FKKT_PROF_STOP(unite_filtered);
        (void)before;
        if (done) return true;
    }
    return false;
}

// Bucketed Kruskal: the minimum spanning forest of a[0..m) on top of the
// current union-find state, appending the chosen records. `a` is consumed,
// `buf` is scratch of equal size, and every key lies in [lo, hi]. Returns
// true when a single component remains. Buckets are processed lazily, so an
// early finish never sorts the buckets after it.
inline bool core(UnionFind& uf, int& comps, Rec* a, std::size_t m, Rec* buf, std::vector<Rec>& out,
                 std::uint32_t lo, std::uint32_t hi, int plan) {
    if (m == 0) return false;
    if (m <= kSmall || hi == lo) {
        std::uint32_t mn, mx;
        const std::size_t c = filter_roots(uf, a, m, a, mn, mx, plan);
        if (c > 1) sort_recs(a, c, buf, mn, mx);
        return unite_sorted(uf, comps, a, c, out);
    }
    int shift;
    std::uint32_t buckets;
    bucket_plan(m, lo, hi, shift, buckets);
    std::uint32_t start[(1u << kMaxBucketBits) + 2];
    std::uint32_t pos[(1u << kMaxBucketBits) + 1];
    std::memset(start, 0, sizeof(std::uint32_t) * (buckets + 1));
    for (std::size_t i = 0; i < m; ++i) ++start[((a[i].key - lo) >> shift) + 1];
    for (std::uint32_t b = 0; b < buckets; ++b) start[b + 1] += start[b];
    std::memcpy(pos, start, sizeof(std::uint32_t) * buckets);
    for (std::size_t i = 0; i < m; ++i) buf[pos[(a[i].key - lo) >> shift]++] = a[i];
    return process_buckets(uf, comps, buf, start, buckets, a, false, out, plan, lo, hi, shift);
}

// The core fed straight from the caller's edges, on top of an existing
// union-find. With `above` set, only edges whose key exceeds *above take part
// (the rest were handled earlier); the caller may then pass their count and
// the largest key to save a pass. Uses one buffer of the participating edges
// plus one bucket of scratch.
template <class T, class A>
bool core_from_input(UnionFind& uf, int& comps, int n, const T* a, std::size_t m, const std::uint32_t* above,
                     std::size_t known_live, std::uint32_t known_hi, std::vector<Rec>& out, Stats* st) {
    // Keys at or below the floor are skipped without a data-dependent branch.
    const bool all = above == nullptr;
    const std::uint32_t floor_key = all ? 0 : *above;
    std::uint32_t lo = kInf, hi = 0;
    std::size_t live = 0;
    if (!all && known_live > 0) {
        live = known_live;
        lo = floor_key + 1;
        hi = known_hi;
    } else {
        for (std::size_t i = 0; i < m; ++i) {
            const std::uint32_t k = A::key(a[i]);
            const bool take = all | (k > floor_key);
            live += take;
            lo = take ? std::min(lo, k) : lo;
            hi = take ? std::max(hi, k) : hi;
        }
    }
    if (live == 0) return false;
    if (st) st->core_edges += live;
    std::unique_ptr<Rec[]> buf(new Rec[live + 1]);  // one spare slot absorbs skipped writes
    const int plan = prefetch_plan(n);
    if (live <= kSmall || hi == lo) {
        std::size_t c = 0;
        for (std::size_t i = 0; i < m; ++i) {
            const std::uint32_t k = A::key(a[i]);
            buf[c] = Rec{k, A::u(a[i]), A::v(a[i]), A::id(a[i])};
            c += all | (k > floor_key);
        }
        std::unique_ptr<Rec[]> scratch(new Rec[live]);
        return core(uf, comps, buf.get(), live, scratch.get(), out, lo, hi, plan);
    }
    int shift;
    std::uint32_t buckets;
    bucket_plan(live, lo, hi, shift, buckets);
    std::uint32_t start[(1u << kMaxBucketBits) + 2];
    std::uint32_t pos[(1u << kMaxBucketBits) + 2];
    std::memset(start, 0, sizeof(std::uint32_t) * (buckets + 2));
    for (std::size_t i = 0; i < m; ++i) {
        const std::uint32_t k = A::key(a[i]);
        const bool take = all | (k > floor_key);
        // Skipped keys count toward slot buckets + 1, which nothing reads.
        ++start[take ? ((k - lo) >> shift) + 1 : buckets + 1];
    }
    std::size_t widest = 0;
    for (std::uint32_t b = 0; b < buckets; ++b) {
        widest = std::max<std::size_t>(widest, start[b + 1]);
        start[b + 1] += start[b];
    }
    std::memcpy(pos, start, sizeof(std::uint32_t) * buckets);
    pos[buckets] = static_cast<std::uint32_t>(live);  // the spare slot
    Rec* dst = buf.get();
    for (std::size_t i = 0; i < m; ++i) {
        const std::uint32_t k = A::key(a[i]);
        const bool take = all | (k > floor_key);
        const std::uint32_t b = take ? (k - lo) >> shift : buckets;
        Rec& r = dst[pos[b]];
        r.key = k;
        r.u = A::u(a[i]);
        r.v = A::v(a[i]);
        r.id = A::id(a[i]);
        pos[b] += take;
    }
    std::unique_ptr<Rec[]> scratch(new Rec[widest]);
    return process_buckets(uf, comps, dst, start, buckets, scratch.get(), true, out, plan, lo, hi, shift);
}

// Sparse path: the bucketed core on the whole input.
template <class T, class A>
void msf_core(int n, const T* a, std::size_t m, std::vector<Rec>& out, Stats* st) {
    if (m == 0) return;
    UnionFind uf(n);
    int comps = n;
    core_from_input<T, A>(uf, comps, n, a, m, nullptr, 0, 0, out, st);
}

// ------------------------------------------------- component labels, giant

struct Labels {
    std::unique_ptr<std::int32_t[]> comp;  // vertex -> dense component id
    std::vector<std::int32_t> rep;         // component id -> a member vertex (its root)
    std::unique_ptr<std::uint64_t[]> giant_bits;
    std::unique_ptr<std::uint8_t[]> giant_bytes;
    std::int32_t giant = 0;  // id of the largest component
    int giant_size = 0;
};

inline Labels label_components(UnionFind& uf, int n, int comps) {
    Labels L;
    L.comp.reset(new std::int32_t[static_cast<std::size_t>(n)]);
    L.rep.reserve(static_cast<std::size_t>(comps));
    int giant_root = 0;
    for (int x = 0; x < n; ++x) {
        if (!uf.is_root(x)) continue;
        L.comp[x] = static_cast<std::int32_t>(L.rep.size());
        L.rep.push_back(x);
        if (uf.size_of_root(x) > L.giant_size) {
            L.giant_size = uf.size_of_root(x);
            giant_root = x;
        }
    }
    L.giant = L.comp[giant_root];
    for (int x = 0; x < n; ++x)
        if (!uf.is_root(x)) L.comp[x] = L.comp[uf.find_flat(x)];
    return L;
}

// Compact "is this vertex in the largest component" table. Bytes are faster
// while they fit the cache; beyond that one bit per vertex wins.
inline void build_giant_membership(Labels& L, int n) {
    if (n <= (1 << 18)) {
        L.giant_bytes.reset(new std::uint8_t[static_cast<std::size_t>(n)]);
        for (int x = 0; x < n; ++x) L.giant_bytes[x] = L.comp[x] == L.giant;
        return;
    }
    const std::size_t words = (static_cast<std::size_t>(n) + 63) / 64;
    L.giant_bits.reset(new std::uint64_t[words]);
    for (std::size_t w = 0; w < words; ++w) {
        const int end = static_cast<int>(std::min<std::size_t>(static_cast<std::size_t>(n), (w + 1) * 64));
        std::uint64_t word = 0;
        for (int x = static_cast<int>(w * 64); x < end; ++x)
            word |= static_cast<std::uint64_t>(L.comp[x] == L.giant) << (x & 63);
        L.giant_bits[w] = word;
    }
}

// Tests used while streaming edges: is this heavy edge certainly dead?
struct InGiantBytes {
    const std::uint8_t* b;
    bool dead(int u, int v) const { return (b[u] & b[v]) != 0; }
};
struct InGiantBits {
    const std::uint64_t* w;
    bool dead(int u, int v) const {
        return ((w[static_cast<std::size_t>(u) >> 6] >> (u & 63)) & (w[static_cast<std::size_t>(v) >> 6] >> (v & 63)) &
                1) != 0;
    }
};
struct SameComponent {
    const std::int32_t* comp;
    bool dead(int u, int v) const { return comp[u] == comp[v]; }
};

// Growable record buffer for loops that write unconditionally and advance
// conditionally: call ensure(k) before k such writes.
struct Appender {
    std::unique_ptr<Rec[]> data;
    std::size_t size = 0, cap = 0;
    explicit Appender(std::size_t initial) : data(new Rec[initial > 0 ? initial : 1]), cap(initial > 0 ? initial : 1) {}
    void ensure(std::size_t extra) {
        if (size + extra <= cap) return;
        const std::size_t grown = cap * 2 + extra;
        std::unique_ptr<Rec[]> bigger(new Rec[grown]);
        std::memcpy(bigger.get(), data.get(), size * sizeof(Rec));
        data.swap(bigger);
        cap = grown;
    }
};

// -------------------------------------------------------------- spine labels

// Spine labels of a forest F on vertices [0, n), F sorted by key. Build the
// Kruskal tree (one internal node per forest edge), walk its heavy path from
// the root of the largest tree down to a leaf r, and give every vertex x the
// key of the node where x leaves that path: label(x) is the largest key on
// the forest path from x to r. Then for any u, v in that tree
//     pathmax(u, v) <= max(label(u), label(v)),   with equality when they differ,
// so "key >= max(label(u), label(v))" certifies an edge F-heavy with two
// loads. Vertices outside the largest tree get kInf and are never filtered.
// Only the optional uniform-sampling step uses this.
inline void spine_labels(int n, const Rec* forest, std::size_t f, std::uint32_t* label) {
    for (int x = 0; x < n; ++x) label[x] = kInf;
    if (f == 0) return;
    constexpr std::uint64_t kSpine = std::uint64_t{1} << 40;
    UnionFind uf(n);
    std::unique_ptr<std::int32_t[]> top(new std::int32_t[static_cast<std::size_t>(n)]);
    for (int x = 0; x < n; ++x) top[x] = x;  // tree node currently representing each root
    std::unique_ptr<std::int32_t[]> heavy(new std::int32_t[f]), light(new std::int32_t[f]);
    std::unique_ptr<std::uint64_t[]> ctx(new std::uint64_t[f]);
    std::unique_ptr<std::uint32_t[]> own(new std::uint32_t[f]);
    std::unique_ptr<std::uint8_t[]> is_child(new std::uint8_t[f]);
    std::memset(is_child.get(), 0, f);
    std::size_t used = 0;
    int best_size = 0;
    std::int32_t best_node = -1;
    for (std::size_t k = 0; k < f; ++k) {
        const int a = uf.find(forest[k].u), b = uf.find(forest[k].v);
        if (a == b) continue;  // not a forest edge; ignore
        const int sa = uf.size_of_root(a), sb = uf.size_of_root(b);
        const std::int32_t na = top[a], nb = top[b];
        heavy[used] = sa >= sb ? na : nb;
        light[used] = sa >= sb ? nb : na;
        own[used] = forest[k].key;
        if (na >= n) is_child[na - n] = 1;
        if (nb >= n) is_child[nb - n] = 1;
        top[uf.link(a, b)] = n + static_cast<std::int32_t>(used);
        if (sa + sb > best_size) {  // the last node to reach the largest size is that tree's root
            best_size = sa + sb;
            best_node = static_cast<std::int32_t>(used);
        }
        ++used;
    }
    const auto assign = [&](std::int32_t node, std::uint64_t value) {
        if (node < n) label[node] = value == kSpine ? 0u : static_cast<std::uint32_t>(value);
        else ctx[node - n] = value;
    };
    // Parents were created after their children: walk nodes newest first.
    for (std::size_t k = used; k-- > 0;) {
        const std::uint64_t c = is_child[k] ? ctx[k] : (static_cast<std::int32_t>(k) == best_node ? kSpine : kInf);
        if (c == kSpine) {
            assign(heavy[k], kSpine);
            assign(light[k], own[k]);
        } else {
            assign(heavy[k], c);
            assign(light[k], c);
        }
    }
}

// ------------------------------------------------- input already in order

// +1 when keys are non-decreasing in input order, -1 when non-increasing,
// 0 otherwise. A few strided probes reject unsorted inputs at once; only
// inputs that pass are read in full.
template <class T, class A>
int key_order(const T* a, std::size_t m) {
    constexpr std::size_t kProbes = 64;
    if (m < 2 * kProbes) return 0;
    const std::size_t step = m / kProbes;
    bool rises = false, falls = false;
    for (std::size_t i = 1; i < kProbes; ++i) {
        const std::uint32_t before = A::key(a[(i - 1) * step]), k = A::key(a[i * step]);
        rises |= k > before;
        falls |= k < before;
    }
    if (rises && falls) return 0;
    for (std::size_t base = 1; base < m; base += kBlock) {
        const std::size_t end = std::min(m, base + kBlock);
        for (std::size_t i = base; i < end; ++i) {
            rises |= A::key(a[i]) > A::key(a[i - 1]);
            falls |= A::key(a[i]) < A::key(a[i - 1]);
        }
        if (rises && falls) return 0;
    }
    return falls ? -1 : 1;
}

// Kruskal straight along an input that is already in weight order (backwards
// when it is in decreasing order): nothing to sort, and the scan stops as
// soon as the forest is spanning.
template <class T, class A>
void kruskal_in_order(int n, const T* a, std::size_t m, bool backwards, std::vector<Rec>& out) {
    UnionFind uf(n);
    int comps = n;
    const int plan = prefetch_plan(n);
    const std::size_t d = static_cast<std::size_t>(plan < 0 ? -plan : plan);
    const auto at = [=](std::size_t j) -> const T& { return a[backwards ? m - 1 - j : j]; };
    for (std::size_t j = 0; j < m; ++j) {
        if (plan < 0) {
            if (j + 2 * d < m) {
                uf.prefetch(A::u(at(j + 2 * d)));
                uf.prefetch(A::v(at(j + 2 * d)));
            }
            if (j + d < m) {
                uf.prefetch_second(A::u(at(j + d)));
                uf.prefetch_second(A::v(at(j + d)));
            }
        } else if (j + d < m) {
            uf.prefetch(A::u(at(j + d)));
            uf.prefetch(A::v(at(j + d)));
        }
        const T& e = at(j);
        const int u = A::u(e), v = A::v(e);
        const int ru = uf.find_flat(u), rv = uf.find_flat(v);
        if (ru == rv) continue;
        uf.link(ru, rv);
        out.push_back(Rec{A::key(e), u, v, A::id(e)});
        if (--comps == 1) return;
    }
}

// ------------------------------------------------------------ the algorithm

// Appends a minimum spanning forest of a[0..m) to `out`. Each appended record
// keeps its caller id; its endpoints are vertices of this call's namespace
// that the edge connects once lighter forest edges are contracted.
template <class T, class A>
void msf(int n, const T* a, std::size_t m, std::vector<Rec>& out, const Params& P, Stats* st, int depth) {
    if (n <= 1 || m == 0) return;
    if (st) {
        ++st->calls;
        st->max_depth = std::max(st->max_depth, depth);
    }
    if (depth == 0 && P.detect_sorted) {
        const int order = key_order<T, A>(a, m);
        if (order != 0) {
            if (st) ++st->sorted_inputs;
            kruskal_in_order<T, A>(n, a, m, order < 0, out);
            return;
        }
    }
    const bool dense = depth < P.max_depth && m >= P.min_dense_edges &&
                       static_cast<double>(m) > P.dense_ratio * static_cast<double>(n);
    if (!dense) {
        msf_core<T, A>(n, a, m, out, st);
        return;
    }
    if (st) ++st->dense_calls;
    PhaseTimer timer(st != nullptr && depth == 0);
    Stats unused;
    Stats& ts = st ? *st : unused;

    // --- Pilot: a small jittered sample of keys fixes the thresholds. ---
    const std::size_t pilot_n = std::min({kPilot, m, std::max<std::size_t>(m / 64, 1024)});
    std::vector<std::uint32_t> pilot(pilot_n);
    {
        const std::size_t step = m / pilot_n;
        for (std::size_t i = 0; i < pilot_n; ++i) {
            const std::size_t jitter = step > 1 ? static_cast<std::size_t>(mix(P.seed + i + depth) % step) : 0;
            pilot[i] = A::key(a[i * step + jitter]);
        }
        std::sort(pilot.begin(), pilot.end());
    }
    const auto quantile_key = [&](double edges) {
        const double q = edges / static_cast<double>(m);
        return pilot[std::min(pilot_n - 1, static_cast<std::size_t>(q * static_cast<double>(pilot_n)))];
    };
    const double light_target = P.light_mult * static_cast<double>(n);
    const std::uint32_t t_light = quantile_key(light_target);
    const double reserve_target = (0.5 * std::log(static_cast<double>(n)) + P.reserve_slack) * static_cast<double>(n);
    const bool use_reserve = P.reserve && reserve_target > light_target &&
                             reserve_target <= P.reserve_max_quantile * static_cast<double>(m);
    const std::uint32_t t_reserve = use_reserve ? std::max(t_light, quantile_key(reserve_target)) : t_light;
    timer.lap(ts.t_pilot);

    // --- Pass 1: copy out the light edges, and the reserve band behind them. ---
    // Every record is written; only the counters depend on the comparison.
    Appender light(static_cast<std::size_t>(light_target * 1.25) + 2 * kBlock);
    Appender reserve(use_reserve ? static_cast<std::size_t>((reserve_target - light_target) * 1.25) + 2 * kBlock : 1);
    std::uint32_t lo = kInf, hi_all = 0;
    for (std::size_t base = 0; base < m; base += kBlock) {
        const std::size_t end = std::min(m, base + kBlock);
        light.ensure(kBlock);
        Rec* dl = light.data.get();
        std::size_t nl = light.size;
        if (use_reserve) {
            reserve.ensure(kBlock);
            Rec* dr = reserve.data.get();
            std::size_t nr = reserve.size;
            for (std::size_t i = base; i < end; ++i) {
                const std::uint32_t k = A::key(a[i]);
                const Rec r{k, A::u(a[i]), A::v(a[i]), A::id(a[i])};
                dl[nl] = r;
                dr[nr] = r;
                nl += k <= t_light;
                nr += (k > t_light) & (k <= t_reserve);
                lo = std::min(lo, k);
                hi_all = std::max(hi_all, k);
            }
            reserve.size = nr;
        } else {
            for (std::size_t i = base; i < end; ++i) {
                const std::uint32_t k = A::key(a[i]);
                dl[nl].key = k;
                dl[nl].u = A::u(a[i]);
                dl[nl].v = A::v(a[i]);
                dl[nl].id = A::id(a[i]);
                nl += k <= t_light;
                lo = std::min(lo, k);
                hi_all = std::max(hi_all, k);
            }
        }
        light.size = nl;
    }
    const std::size_t nl = light.size;
    if (st) {
        st->light_edges += nl;
        st->reserve_edges += reserve.size;
    }
    timer.lap(ts.t_select);

    // --- Contract: Kruskal on the light prefix. ---
    UnionFind uf(n);
    int comps = n;
    const int plan = prefetch_plan(n);
    {
        std::unique_ptr<Rec[]> scratch(new Rec[nl > 0 ? nl : 1]);
        const bool done = core(uf, comps, light.data.get(), nl, scratch.get(), out, lo, t_light, plan);
        if (done || nl == m) return;
    }
    light.data.reset();
    timer.lap(ts.t_core);

    // --- Reserve: filter the band against the light components and keep going. ---
    std::size_t handled = nl;          // edges with key <= threshold
    std::uint32_t threshold = t_light;
    // The band can only finish the job when few components are left over.
    if (use_reserve && reserve.size > 0 &&
        static_cast<double>(comps - 1) <= P.reserve_straggler_limit * static_cast<double>(n)) {
        Labels L = label_components(uf, n, comps);
        Rec* r = reserve.data.get();
        {
            std::size_t inside = 0;
            const std::size_t probes = std::min<std::size_t>(reserve.size, 1024), step = reserve.size / probes;
            for (std::size_t i = 0; i < probes; ++i)
                inside += L.comp[r[i * step].u] == L.giant && L.comp[r[i * step].v] == L.giant;
            if (2 * inside >= probes) build_giant_membership(L, n);
        }
        // The same two stages as the heavy pass below, in place.
        std::size_t candidates = 0;
        const auto collect = [&](auto test) {
            for (std::size_t i = 0; i < reserve.size; ++i) {
                const Rec e = r[i];
                r[candidates] = e;
                candidates += !test.dead(e.u, e.v);
            }
        };
        if (L.giant_bits) collect(InGiantBits{L.giant_bits.get()});
        else if (L.giant_bytes) collect(InGiantBytes{L.giant_bytes.get()});
        else collect(SameComponent{L.comp.get()});
        std::size_t kept = 0;
        std::uint32_t mn = kInf, mx = 0;
        for (std::size_t i = 0; i < candidates; ++i) {
            const Rec e = r[i];
            r[kept] = e;
            const bool keep = L.comp[e.u] != L.comp[e.v];
            kept += keep;
            mn = keep ? std::min(mn, e.key) : mn;
            mx = keep ? std::max(mx, e.key) : mx;
        }
        if (st) st->reserve_survivors += kept;
        bool done = false;
        if (kept > 0) {
            std::unique_ptr<Rec[]> scratch(new Rec[kept]);
            done = core(uf, comps, r, kept, scratch.get(), out, mn, mx, plan);
        }
        handled += reserve.size;
        threshold = t_reserve;
        if (done || handled == m) {
            if (st) ++st->reserve_finished;
            timer.lap(ts.t_reserve);
            return;
        }
    }
    reserve.data.reset();
    timer.lap(ts.t_reserve);

    // --- Probe: how many heavy edges still cross components? ---
    const std::size_t heavy = m - handled;
    double cross_fraction = 0.0;
    {
        const std::size_t probes = std::min<std::size_t>(m, 4096);
        const std::size_t step = m / probes;
        std::size_t seen = 0, cross = 0;
        for (std::size_t i = 0; i < probes; ++i) {
            const std::size_t jitter = step > 1 ? static_cast<std::size_t>(mix(P.seed * 3 + i) % step) : 0;
            const T& e = a[i * step + jitter];
            if (A::key(e) <= threshold) continue;
            ++seen;
            cross += uf.find(A::u(e)) != uf.find(A::v(e));
        }
        if (seen > 0) cross_fraction = static_cast<double>(cross) / static_cast<double>(seen);
    }
    const double population = cross_fraction * static_cast<double>(heavy);  // expected survivors
    // The light forest did its job when few heavy edges still cross components.
    const bool good_round = cross_fraction < P.good_cross;
    const bool sample = !good_round && comps > 2 &&
                        (P.sample_mode == 1 ||
                         (P.sample_mode == 2 && population > P.sample_density * static_cast<double>(comps)));
    if (!good_round && !sample && cross_fraction >= P.direct_cross) {
        // Filtering would remove little: keep running Kruskal on the rest,
        // straight from the input and on the same union-find.
        if (st) ++st->direct_finishes;
        core_from_input<T, A>(uf, comps, n, a, m, &threshold, heavy, hi_all, out, st);
        timer.lap(ts.t_residual);
        return;
    }

    // --- Label components; give the giant a compact membership table. ---
    Labels L = label_components(uf, n, comps);
    const int n2 = static_cast<int>(L.rep.size());
    const std::int32_t* cp = L.comp.get();
    {
        // The table pays when most heavy edges lie inside the giant.
        const std::size_t probes = std::min<std::size_t>(m, 2048);
        const std::size_t step = m / probes;
        std::size_t seen = 0, inside = 0;
        for (std::size_t i = 0; i < probes; ++i) {
            const T& e = a[i * step];
            if (A::key(e) <= threshold) continue;
            ++seen;
            inside += cp[A::u(e)] == L.giant && cp[A::v(e)] == L.giant;
        }
        if (seen > 0 && 2 * inside >= seen) build_giant_membership(L, n);
    }
    timer.lap(ts.t_label);

    // --- Optional: MSF of a uniform sample of the crossing heavy edges. ---
    std::vector<Rec> forest;
    std::unique_ptr<std::uint32_t[]> label;
    if (sample) {
        double want = std::sqrt(static_cast<double>(n2) * std::max(1.0, population));
        want = std::max(want, 2.0 * n2);
        const double rate = std::min(1.0, want / std::max(1.0, population));
        const std::size_t stride = std::max<std::size_t>(1, static_cast<std::size_t>(1.0 / rate));
        std::vector<Rec> picked;
        picked.reserve(static_cast<std::size_t>(want * 1.2) + 1024);
        for (std::size_t base = 0, j = 0; base < m; base += stride, ++j) {
            const std::size_t jitter = stride > 1 ? static_cast<std::size_t>(mix(P.seed * 7 + j + depth) % stride) : 0;
            const T& e = a[std::min(m - 1, base + jitter)];
            const std::uint32_t k = A::key(e);
            if (k <= threshold) continue;
            const std::int32_t cu = cp[A::u(e)], cv = cp[A::v(e)];
            if (cu == cv) continue;
            picked.push_back(Rec{k, cu, cv, A::id(e)});
        }
        if (st) {
            st->sampled += picked.size();
            ++st->sampled_calls;
        }
        msf<Rec, RecAccess>(n2, picked.data(), picked.size(), forest, P, st, depth + 1);
        if (st) st->sample_forest += forest.size();
        label.reset(new std::uint32_t[static_cast<std::size_t>(n2)]);
        spine_labels(n2, forest.data(), forest.size(), label.get());
    }
    timer.lap(ts.t_sample);

    // --- Pass 2: discard heavy edges that are certainly not in the forest. ---
    // Stage one streams the input once and keeps the candidates with a
    // branch-free append: with a giant table, every heavy edge not inside the
    // giant; otherwise every heavy edge that crosses components. Stage two
    // resolves the (few) candidates in a tight loop, so its cache-missing
    // lookups overlap instead of queueing behind a mispredicted branch.
    Appender residual(forest.size() + static_cast<std::size_t>(population * 1.25) + 2 * kBlock);
    std::memcpy(residual.data.get(), forest.data(), forest.size() * sizeof(Rec));
    residual.size = forest.size();
    const auto collect = [&](auto test) {
        for (std::size_t base = 0; base < m; base += kBlock) {
            const std::size_t end = std::min(m, base + kBlock);
            residual.ensure(kBlock);
            Rec* d = residual.data.get();
            std::size_t c = residual.size;
            for (std::size_t i = base; i < end; ++i) {
                const T& e = a[i];
                const std::uint32_t k = A::key(e);
                const int u = A::u(e), v = A::v(e);
                d[c].key = k;
                d[c].u = u;
                d[c].v = v;
                d[c].id = A::id(e);
                c += !((k <= threshold) | test.dead(u, v));
            }
            residual.size = c;
        }
    };
    if (L.giant_bits) collect(InGiantBits{L.giant_bits.get()});
    else if (L.giant_bytes) collect(InGiantBytes{L.giant_bytes.get()});
    else collect(SameComponent{cp});
    const std::size_t candidates = residual.size - forest.size();
    const std::uint32_t* lab = label.get();
    std::size_t kept = forest.size(), label_hits = 0;
    {
        Rec* d = residual.data.get();
        for (std::size_t j = forest.size(); j < residual.size; ++j) {
            if (j + 16 < residual.size) {
                __builtin_prefetch(cp + d[j + 16].u);
                __builtin_prefetch(cp + d[j + 16].v);
            }
            const Rec e = d[j];
            const std::int32_t cu = cp[e.u], cv = cp[e.v];
            bool keep = cu != cv;
            if (lab) {
                const std::uint32_t mx = std::max(lab[cu], lab[cv]);
                const bool f_heavy = (mx != kInf) & (e.key >= mx);
                label_hits += keep & f_heavy;
                keep &= !f_heavy;
            }
            d[kept] = Rec{e.key, cu, cv, e.id};
            kept += keep;
        }
    }
    if (st) {
        st->heavy_scanned += heavy;
        st->giant_hits += heavy - candidates;
        st->component_hits += candidates - (kept - forest.size()) - label_hits;
        st->label_hits += label_hits;
        st->survivors += kept - forest.size();
    }
    residual.size = kept;
    const std::vector<std::int32_t> rep = std::move(L.rep);
    L = Labels();
    label.reset();
    timer.lap(ts.t_filter);

    // --- Recurse on the contracted remainder; map endpoints back. ---
    const std::size_t before = out.size();
    // Only a good round earns another filter round; otherwise Kruskal finishes.
    if (good_round || sample) msf<Rec, RecAccess>(n2, residual.data.get(), residual.size, out, P, st, depth + 1);
    else msf_core<Rec, RecAccess>(n2, residual.data.get(), residual.size, out, st);
    for (std::size_t i = before; i < out.size(); ++i) {
        out[i].u = rep[static_cast<std::size_t>(out[i].u)];
        out[i].v = rep[static_cast<std::size_t>(out[i].v)];
    }
    timer.lap(ts.t_residual);
}

}  // namespace detail

// Minimum spanning forest of an edge array; returns the ids of the chosen
// edges. T is read through A: by default a struct with int members from, to,
// cost and id.
template <class T, class A = FieldAccess<T>>
std::vector<int> minimum_spanning_forest(int n, const T* edges, std::size_t m, const Params& params = Params(),
                                         Stats* stats = nullptr) {
    std::vector<Rec> chosen;
    chosen.reserve(static_cast<std::size_t>(n > 0 ? n : 1));
    detail::msf<T, A>(n, edges, m, chosen, params, stats, 0);
    std::vector<int> ids(chosen.size());
    for (std::size_t i = 0; i < chosen.size(); ++i) ids[i] = chosen[i].id;
    return ids;
}

// The repository's tuple convention: (from, to, cost, id).
inline std::vector<int> minimum_spanning_forest(int n, const std::vector<std::tuple<int, int, int, int>>& edges,
                                                const Params& params = Params(), Stats* stats = nullptr) {
    return minimum_spanning_forest<std::tuple<int, int, int, int>, TupleAccess>(n, edges.data(), edges.size(), params,
                                                                                stats);
}

}  // namespace fkkt

#endif  // FILTER_KKT_HPP
