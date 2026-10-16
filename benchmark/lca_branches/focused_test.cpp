// Prepared source only. Three distinct classes avoid mixed-definition ODR.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include "benchmark/work_metrics.hpp"
#include "after/common/lca_branch_diagnostic.hpp"

#ifndef KKT_ENABLE_WORK_STATS
#error "The focused branch diagnostic requires work counters"
#endif
#ifdef KKT_DIAGNOSTIC_LCA_BRANCHES
#error "This test controls diagnostic instrumentation around each include"
#endif
static_assert(benchmark_work::field_count == 65, "Review work schema drift");
static_assert(std::numeric_limits<int>::digits == 31, "Declared integer domain");
static_assert(sizeof(std::size_t) <= sizeof(std::uint64_t), "Euler count conversion");

#define verifier_detail original_depth
#include "before/verifier/experimental_depth_queries.hpp"
#undef verifier_detail
#undef KKT_EXPERIMENTAL_DEPTH_QUERIES_HPP
#define verifier_detail macro_off_depth
#include "after/verifier/experimental_depth_queries.hpp"
#undef verifier_detail
#undef KKT_EXPERIMENTAL_DEPTH_QUERIES_HPP
#define verifier_detail observed_depth
#define KKT_DIAGNOSTIC_LCA_BRANCHES
#include "after/verifier/experimental_depth_queries.hpp"
#undef KKT_DIAGNOSTIC_LCA_BRANCHES
#undef verifier_detail

namespace {
using Work = kkt_work::WorkStats;
using Counts = kkt_lca_diagnostic::Stats;
using Branch = kkt_lca_diagnostic::Branch;
std::uint64_t trees = 0, pairs_checked = 0, negatives = 0, tail_pairs = 0;
std::array<std::uint64_t, 3> branch_coverage{};
unsigned middle_level_mask = 0;

void check(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}
unsigned division_log(std::uint64_t value) {
    check(value > 0, "oracle positive domain");
    unsigned answer = 0;
    while (value > 1) { value /= 2; ++answer; }
    return answer;
}
void same_work(const Work& a, const Work& b) {
    for (const auto& field : benchmark_work::fields)
        check(a.*field.member == b.*field.member,
              std::string("work mismatch: ") + field.name);
}
void same_counts(const Counts& a, const Counts& b) {
    for (std::size_t i = 0; i < a.by_vertex_log2.size(); ++i) {
        const auto& x = a.by_vertex_log2[i]; const auto& y = b.by_vertex_log2[i];
        check(x.builds == y.builds && x.vertices == y.vertices &&
              x.euler_entries == y.euler_entries && x.sparse_cells == y.sparse_cells &&
              x.queries == y.queries && x.query_weighted_vertices == y.query_weighted_vertices &&
              x.query_weighted_euler_entries == y.query_weighted_euler_entries &&
              x.query_weighted_sparse_cells == y.query_weighted_sparse_cells &&
              x.middle_levels == y.middle_levels,
              "branch diagnostic differs in size bucket " + std::to_string(i));
    }
}
int ancestor(int u, int v, const std::vector<int>& parent, const std::vector<int>& depth) {
    while (depth[u] > depth[v]) u = parent[u];
    while (depth[v] > depth[u]) v = parent[v];
    while (u != v) { u = parent[u]; v = parent[v]; }
    return u;
}
// Explicit traversal frames, independent of the recursive implementation.
std::pair<std::vector<int>, int> visits(const std::vector<std::vector<int>>& children, int root) {
    struct Frame { int vertex; std::size_t next; };
    std::vector<Frame> stack{{root, 0}};
    std::vector<int> first(children.size(), -1);
    int cursor = 0; first[root] = cursor++;
    while (!stack.empty()) {
        auto& frame = stack.back();
        if (frame.next < children[frame.vertex].size()) {
            const int child = children[frame.vertex][frame.next++];
            check(first[child] == -1, "oracle tree is not rooted");
            first[child] = cursor++;
            stack.push_back({child, 0});
        } else {
            stack.pop_back();
            if (!stack.empty()) ++cursor;
        }
    }
    check(std::all_of(first.begin(), first.end(), [](int x) { return x >= 0; }),
          "oracle tree misses a vertex");
    return {first, cursor};
}
Counts oracle_counts(int n, int euler, const std::vector<int>& first,
                     const std::vector<std::pair<int,int>>& pairs) {
    check(euler == 2*n-1, "independent Euler cardinality");
    const int width = std::max(1, static_cast<int>(division_log(euler))/2);
    const int blocks = euler/width + (euler%width != 0);
    const std::uint64_t cells = static_cast<std::uint64_t>(blocks)*(division_log(blocks)+1);
    Counts result; auto& b = result.by_vertex_log2[division_log(n)];
    b.builds = 1; b.vertices = n; b.euler_entries = euler; b.sparse_cells = cells;
    for (const auto& pair : pairs) {
        const int left = std::min(first[pair.first], first[pair.second]);
        const int right = std::max(first[pair.first], first[pair.second]);
        const int a = left/width, z = right/width;
        const unsigned kind = a == z ? 0 : z-a == 1 ? 1 : 2;
        ++b.queries[kind]; ++branch_coverage[kind];
        b.query_weighted_vertices[kind] += static_cast<std::uint64_t>(n);
        b.query_weighted_euler_entries[kind] += static_cast<std::uint64_t>(euler);
        b.query_weighted_sparse_cells[kind] += cells;
        if (euler%width && z == blocks-1) ++tail_pairs;
        if (kind == 2) {
            const unsigned level = division_log(static_cast<unsigned>(z-a-1));
            ++b.middle_levels[level]; middle_level_mask |= 1u << level;
        }
    }
    return result;
}
template<class Lca>
std::pair<Work, Counts> run_queries(int n, const std::vector<std::vector<int>>& children,
                                 int root, const std::vector<std::pair<int,int>>& pairs,
                                 const std::vector<int>& wanted) {
    Work work; Counts counts;
    {
        kkt_work::ScopedWorkStats work_scope(work);
        kkt_lca_diagnostic::ScopedStats count_scope(counts);
        Lca lca; lca = Lca(n, children, root); // Exercise actual default/move assignment use.
        for (std::size_t i = 0; i < pairs.size(); ++i)
            check(lca.query_depth(pairs[i].first, pairs[i].second) == wanted[i],
                  "numeric depth differs from independent parent walk");
    }
    check(kkt_lca_diagnostic::active == nullptr, "recorder leaked past scope");
    check(work.lca_calls == 1 && work.lca_vertices == static_cast<unsigned>(n) &&
          work.lca_queries == pairs.size(), "real LCA dispatch missing");
    return {work, counts};
}
void tree(int n, int shape, bool reversed) {
    auto label = [=](int vertex) { return reversed ? n-1-vertex : vertex; };
    std::vector<int> parent(n), depth(n);
    std::vector<std::vector<int>> children(n);
    std::mt19937 rng(9109u + static_cast<unsigned>(n*37 + shape));
    const int root = label(0); parent[root] = root;
    for (int v = 1; v < n; ++v) {
        const int p = shape == 0 ? v-1 : shape == 1 ? 0 : shape == 2 ? (v-1)/2 :
                      shape == 3 ? (v-1)/4 : shape == 4 ? (v <= n/2 ? v-1 : n/2) :
                      static_cast<int>(rng()%static_cast<unsigned>(v));
        parent[label(v)] = label(p); depth[label(v)] = depth[label(p)]+1;
        children[label(p)].push_back(label(v));
    }
    if (reversed) for (auto& row : children) std::reverse(row.begin(), row.end());
    std::vector<std::pair<int,int>> pairs;
    if (n <= 65) {
        for (int u = 0; u < n; ++u) for (int v = 0; v < n; ++v) pairs.emplace_back(u,v);
    } else {
        for (int v = 0; v < n; ++v) { pairs.emplace_back(root,v); pairs.emplace_back(v,v); }
        for (int i = 0; i < 4096; ++i)
            pairs.emplace_back(static_cast<int>(rng()%n), static_cast<int>(rng()%n));
    }
    std::vector<int> wanted; wanted.reserve(pairs.size());
    for (const auto& pair : pairs) wanted.push_back(depth[ancestor(pair.first,pair.second,parent,depth)]);
    const auto visit = visits(children, root);
    const Counts expected = oracle_counts(n, visit.second, visit.first, pairs);
    const auto a = run_queries<original_depth::depth_lca>(n,children,root,pairs,wanted);
    const auto b = run_queries<macro_off_depth::depth_lca>(n,children,root,pairs,wanted);
    const auto c = run_queries<observed_depth::depth_lca>(n,children,root,pairs,wanted);
    same_work(a.first,b.first); same_work(a.first,c.first);
    same_counts(a.second,Counts{}); same_counts(b.second,Counts{}); same_counts(c.second,expected);
    const auto& bucket = expected.by_vertex_log2[division_log(n)];
    check(c.first.lca_euler_entries == bucket.euler_entries &&
          c.first.lca_sparse_cells == bucket.sparse_cells, "construction count reconciliation");
    ++trees; pairs_checked += pairs.size();
}
void no_queries() {
    for (int n : {1,65}) {
        std::vector<std::vector<int>> children(n);
        for (int v = 1; v < n; ++v) children[v-1].push_back(v);
        const auto visit = visits(children,0);
        const std::vector<std::pair<int,int>> pairs;
        const std::vector<int> answers;
        const auto expected = oracle_counts(n,visit.second,visit.first,pairs);
        const auto a = run_queries<original_depth::depth_lca>(n,children,0,pairs,answers);
        const auto b = run_queries<macro_off_depth::depth_lca>(n,children,0,pairs,answers);
        const auto c = run_queries<observed_depth::depth_lca>(n,children,0,pairs,answers);
        same_work(a.first,b.first); same_work(a.first,c.first);
        same_counts(a.second,Counts{}); same_counts(b.second,Counts{}); same_counts(c.second,expected);
    }
}
template<class Function>
void rejects(Function action, const char* expected_message) {
    bool rejected = false;
    try { action(); }
    catch (const std::logic_error& e) {
        check(std::string(e.what()) == expected_message, "wrong rejection path");
        rejected = true;
    }
    check(rejected, "negative diagnostic case returned normally"); ++negatives;
}
void negative_cases() {
    using namespace kkt_lca_diagnostic;
    rejects([] { construction(3,5,5); }, "LCA diagnostic missing recorder");
    rejects([] { query(3,5,5,Branch::same); }, "LCA diagnostic missing recorder");
    rejects([] { (void)log2_positive(0); }, "LCA diagnostic log domain");
    for (int blocks : {0,-1})
        rejects([=] { (void)sparse_cells(blocks); }, "LCA diagnostic block domain");
    {
        Counts counts; ScopedStats scope(counts);
        rejects([&] { ScopedStats nested(counts); }, "LCA diagnostic nested recorder");
        check(active == &counts, "nested rejection changed active recorder");
        for (int n : {0,-1}) {
            rejects([=] { construction(n,5,5); }, "LCA diagnostic context/domain");
            rejects([=] { query(n,5,5,Branch::same); }, "LCA diagnostic context/domain");
        }
        rejects([] { construction(3,0,5); }, "LCA diagnostic Euler domain");
        rejects([] { query(3,0,5,Branch::same); }, "LCA diagnostic Euler domain");
        for (int blocks : {0,-1}) {
            rejects([=] { construction(3,5,blocks); }, "LCA diagnostic block domain");
            rejects([=] { query(3,5,blocks,Branch::same); }, "LCA diagnostic block domain");
        }
        for (unsigned kind : {3u,std::numeric_limits<unsigned>::max()})
            rejects([=] { query(3,5,5,static_cast<Branch>(kind)); }, "LCA diagnostic branch domain");
        for (int level : {-2,-1,32,std::numeric_limits<int>::max()})
            rejects([=] { query(3,5,5,Branch::middle,level); }, "LCA diagnostic middle-level domain");
        for (Branch branch : {Branch::same,Branch::adjacent})
            rejects([=] { query(3,5,5,branch,0); }, "LCA diagnostic middle-level domain");
    }
    check(active == nullptr, "negative scope leaked");
    const auto maximum = std::numeric_limits<std::uint64_t>::max();
    std::uint64_t scalar = maximum-1; add(scalar,1); add(scalar,0);
    check(scalar == maximum, "checked-add valid boundary");
    rejects([&] { add(scalar,1); }, "LCA diagnostic counter overflow");
    check(scalar == maximum, "failed add modified destination");
    for (int field = 0; field < 4; ++field) {
        Counts counts; auto& b = counts.by_vertex_log2[1];
        std::array<std::uint64_t*,4> targets{{&b.builds,&b.vertices,&b.euler_entries,&b.sparse_cells}};
        *targets[field] = maximum;
        ScopedStats scope(counts);
        rejects([] { construction(3,5,5); }, "LCA diagnostic counter overflow");
    }
    for (unsigned kind = 0; kind < 3; ++kind) {
        for (int field = 0; field < (kind == 2 ? 5 : 4); ++field) {
            Counts counts; auto& b = counts.by_vertex_log2[1];
            std::array<std::uint64_t*,5> targets{{&b.queries[kind],&b.query_weighted_vertices[kind],
                &b.query_weighted_euler_entries[kind],&b.query_weighted_sparse_cells[kind],&b.middle_levels[0]}};
            *targets[field] = maximum;
            ScopedStats scope(counts);
            rejects([=] { query(3,5,5,static_cast<Branch>(kind),kind == 2 ? 0 : -1); },
                    "LCA diagnostic counter overflow");
        }
    }
    try { Counts counts; ScopedStats scope(counts); throw std::runtime_error("unwind"); }
    catch (const std::runtime_error&) {}
    check(active == nullptr, "recorder not restored during exception unwind");
    check(sparse_cells(std::numeric_limits<int>::max()) ==
          static_cast<std::uint64_t>(std::numeric_limits<int>::max())*31,
          "largest declared scalar sparse formula");
    check(negatives == 42, "negative-case coverage changed");
}
} // namespace

int main() {
    try {
        negative_cases();
        no_queries();
        for (int n : {1,2,3,4,7,8,9,15,16,17,31,32,33,63,64,65,
                      127,128,129,255,256,257,1023,1024,1025})
            for (int shape = 0; shape < 6; ++shape)
                for (bool reverse : {false,true}) tree(n,shape,reverse);
        check(trees == 300 && pairs_checked == 740040, "focused tree/query coverage changed");
        check(branch_coverage[0] && branch_coverage[1] && branch_coverage[2] && tail_pairs,
              "missing branch or partial-tail coverage");
        check(branch_coverage[0]+branch_coverage[1]+branch_coverage[2] == pairs_checked,
              "oracle query partition");
        check(middle_level_mask == 0x1ffu, "middle levels 0 through 8 not covered exactly");
        std::cout << "PASS lca_branch_focused trees=300 empty_query_cases=2 pairs_per_policy=740040 policies=3 negatives=42"
                  << " levels_mask=" << middle_level_mask << " same=" << branch_coverage[0]
                  << " adjacent=" << branch_coverage[1] << " middle=" << branch_coverage[2]
                  << " partial_tail=" << tail_pairs << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "lca branch focused: " << error.what() << '\n'; return 1;
    }
}
