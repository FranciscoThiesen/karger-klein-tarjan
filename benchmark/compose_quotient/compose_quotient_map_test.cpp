// Focused helper oracle. This does not call the full KKT solver.
#include "kkt/experimental_multigraph_contraction.hpp"
#include "benchmark/work_metrics.hpp"

// Preserve the exact old helper's bytes. Rename only its namespace in this
// test TU, so the new false policy cannot silently replace the old oracle.
#undef KKT_EXPERIMENTAL_MULTIGRAPH_CONTRACTION_HPP
#define kkt_experiment packed_minimum_before
#include "original/kkt/experimental_multigraph_contraction.hpp"
#undef kkt_experiment

// Retain exact accepted packed source as an independent comparator.
#undef KKT_EXPERIMENTAL_MULTIGRAPH_CONTRACTION_HPP
#define kkt_experiment compose_map_before
#include "before/kkt/experimental_multigraph_contraction.hpp"
#undef kkt_experiment

#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>
#include <vector>

#ifndef KKT_ENABLE_WORK_STATS
#error "composed-map oracle requires work counters in every test TU"
#endif
#ifdef NDEBUG
#error "composed-map oracle requires assertions enabled"
#endif

namespace {
using Stats = kkt_work::WorkStats;
using Result = std::pair<std::vector<int>, problem>;
struct Expected {
    Result first;
    Stats second;
    std::uint64_t compose_vertices;
};
std::uint64_t graph_cases = 0, kernel_calls = 0, key_pairs = 0;
std::uint64_t compose_calls = 0, compose_vertices = 0;

void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

void same_problem(const problem& a, const problem& b) {
    require(a.num_vertices == b.num_vertices && a.max_edge_id == b.max_edge_id
            && a.graph_edges == b.graph_edges, "problem fields/order/metadata differ");
}

void same_result(const Result& a, const Result& b) {
    require(a.first == b.first, "selected ID sequence differs");
    same_problem(a.second, b.second);
}

void same_stats(const Stats& a, const Stats& b) {
    static_assert(sizeof(benchmark_work::fields)/sizeof(benchmark_work::fields[0]) == 65,
                  "unexpected work schema");
    for (const auto& field : benchmark_work::fields)
        require(a.*field.member == b.*field.member,
                std::string("work field differs: ")+field.name);
}

// Independent O(n*m) argmin, selected-edge adjacency/BFS components and stable
// quotient construction. It does not use the production successor-walk code,
// packed encoding, DSU, contraction helper or any MST implementation.
Expected oracle(const problem& input) {
    const int n = input.num_vertices;
    const int m = static_cast<int>(input.graph_edges.size());
    std::vector<int> minimum(n, -1);
    for (int v = 0; v < n; ++v) {
        for (int i = 0; i < m; ++i) {
            const auto& e = input.graph_edges[i];
            if (e.from != v && e.to != v) continue;
            if (minimum[v] < 0 || std::pair<int,int>(e.cost,i)
                    < std::pair<int,int>(input.graph_edges[minimum[v]].cost,minimum[v])) minimum[v] = i;
        }
    }
    std::vector<unsigned char> selected(m, 0);
    std::vector<int> ids;
    std::vector<std::vector<int>> adjacency(n);
    int incident_vertices = 0;
    for (int v = 0; v < n; ++v) {
        const int i = minimum[v];
        if (i < 0) continue;
        ++incident_vertices;
        if (selected[i]) continue;
        selected[i] = 1;
        const auto& e = input.graph_edges[i];
        ids.push_back(e.id);
        adjacency[e.from].push_back(e.to);
        adjacency[e.to].push_back(e.from);
    }
    std::vector<int> component(n, -1);
    int count = 0;
    for (int start = 0; start < n; ++start) {
        if (component[start] >= 0) continue;
        std::vector<int> queue{start};
        component[start] = count;
        for (std::size_t j = 0; j < queue.size(); ++j)
            for (int v : adjacency[queue[j]]) if (component[v] < 0) {
                component[v] = count;
                queue.push_back(v);
            }
        ++count;
    }
    Stats stats;
    stats.contraction_calls = 1;
    stats.contraction_vertices = n;
    stats.contraction_edges = m;
    stats.initialized_slots = 2ULL*n;
    stats.contraction_edge_visits = m;
    stats.contraction_vertex_visits = 2ULL*n+2ULL*incident_vertices;
    stats.contraction_arc_visits = 2ULL*incident_vertices;
    if (count <= 1)
        return {{ids, problem(0, std::vector<Edge>{}, input.max_edge_id)}, stats, 0};
    std::vector<unsigned char> crossing_component(count, 0);
    for (const auto& e : input.graph_edges) if (component[e.from] != component[e.to]) {
        crossing_component[component[e.from]] = 1;
        crossing_component[component[e.to]] = 1;
    }
    std::vector<int> compact(count, -1);
    int new_n = 0;
    for (int c = 0; c < count; ++c) if (crossing_component[c]) compact[c] = new_n++;
    std::vector<Edge> quotient;
    for (const auto& e : input.graph_edges) {
        if (component[e.from] == component[e.to]) continue;
        int a = compact[component[e.from]], b = compact[component[e.to]];
        if (a > b) std::swap(a,b);
        quotient.emplace_back(a,b,e.cost,e.id);
    }
    stats.initialized_slots += 2ULL*count;
    stats.contraction_vertex_visits += count;
    stats.contraction_edge_visits += 2ULL*m;
    stats.contraction_output_vertices = new_n;
    stats.contraction_output_edges = quotient.size();
    stats.edge_materializations = quotient.size();
    // Eligibility follows the independent BFS component count above. Even a
    // zero-edge quotient gets this pass when more than one component exists.
    return {{ids, problem(new_n,std::move(quotient),input.max_edge_id)}, stats,
            static_cast<std::uint64_t>(n)};
}

template<class Kernel>
Result checked_call(const problem& input, Kernel kernel, const Result& expected, const Stats& counts) {
    const problem before = input;
    Stats stats;
    Result result;
    { kkt_work::ScopedWorkStats scope(stats); result = kernel(input); }
    same_problem(input,before);
    same_result(result,expected);
    same_stats(stats,counts);
    ++kernel_calls;
    return result;
}

void check(problem input) {
    ++graph_cases;
    const int max_rounds = input.num_vertices+2;
    for (int round = 0; round < max_rounds; ++round) {
        const auto expected = oracle(input);
        checked_call(input, packed_minimum_before::retain_parallel_step, expected.first, expected.second);
        checked_call(input, kkt_experiment::retain_parallel_step, expected.first, expected.second);
        checked_call(input, kkt_experiment::retain_parallel_step_policy<false>, expected.first, expected.second);
        checked_call(input, kkt_experiment::retain_parallel_step_policy<true>, expected.first, expected.second);
        checked_call(input, compose_map_before::retain_parallel_step_policy<true>, expected.first, expected.second);
        auto composed_stats = expected.second;
        composed_stats.contraction_vertex_visits += expected.compose_vertices;
        auto composed = checked_call(input, kkt_experiment::retain_parallel_step_compose_quotient_map,
                                     expected.first, composed_stats);
        ++compose_calls;
        compose_vertices += expected.compose_vertices;
        if (input.graph_edges.empty() || composed.second.graph_edges.empty()) return;
        require(composed.second.num_vertices < input.num_vertices, "contraction did not progress");
        input = std::move(composed.second);
    }
    throw std::runtime_error("unexpected contraction round count");
}

void orders(const problem& original) {
    check(original);
    problem reversed = original;
    std::reverse(reversed.graph_edges.begin(),reversed.graph_edges.end());
    check(reversed);
    problem rotated = original;
    if (!rotated.graph_edges.empty())
        std::rotate(rotated.graph_edges.begin(),rotated.graph_edges.begin()+rotated.graph_edges.size()/2,
                    rotated.graph_edges.end());
    check(rotated);
}

void key_boundaries() {
    static_assert(sizeof(int) == 4 && sizeof(std::uint64_t) == 8, "tested state-width contract");
    constexpr int lo = std::numeric_limits<int>::min(), hi = std::numeric_limits<int>::max();
    const std::array<int,7> costs{{lo,lo+1,-1,0,1,hi-1,hi}};
    const std::array<int,4> positions{{0,1,hi-2,hi-1}};
    require(kkt_experiment::retained_detail::minimum_index(UINT64_MAX) == -1, "sentinel decode");
    for (int a : costs) for (int i : positions) {
        const auto key = kkt_experiment::retained_detail::minimum_key(a,i);
        require(key < UINT64_MAX && kkt_experiment::retained_detail::minimum_index(key) == i,
                "valid extreme key collided with sentinel or failed roundtrip");
        for (int b : costs) for (int j : positions) {
            require((key < kkt_experiment::retained_detail::minimum_key(b,j))
                    == (std::pair<int,int>(a,i) < std::pair<int,int>(b,j)), "packed signed/tie order");
            ++key_pairs;
        }
    }
}

void fixed_cases() {
    const int lo = std::numeric_limits<int>::min(), hi = std::numeric_limits<int>::max();
    orders(problem(0,std::vector<Edge>{},0));
    orders(problem(1,std::vector<Edge>{},hi));
    orders(problem(7,std::vector<Edge>{},std::numeric_limits<std::int64_t>::max()));
    orders(problem(2,{{0,1,hi,lo}},std::int64_t(hi)+1));
    // Helper-only compatibility: loops/repeated external IDs do not enlarge
    // the full solver's loop-free/distinct-ID contract.
    orders(problem(5,{{0,0,lo,7},{0,1,hi,7},{1,1,-1,-8},{2,3,0,0},{2,3,0,lo},
                      {3,2,hi,hi},{4,4,hi,42}},std::numeric_limits<std::int64_t>::max()));
    orders(problem(8,{{0,1,lo,31},{2,3,lo,30},{4,5,lo,29},{6,7,lo,28},
                      {1,2,-1,27},{3,4,-1,26},{5,6,-1,25},{0,7,hi,24},
                      {1,3,0,23},{0,3,0,22},{2,7,hi,21},{6,1,hi,20}},0));
}

void composition_cases() {
    const int lo = std::numeric_limits<int>::min(), hi = std::numeric_limits<int>::max();
    // Inactive components precede, separate and follow active components.
    // Several inactive IDs collapse to compact zero, also used by an active ID.
    orders(problem(9,{{1,2,lo,20},{3,3,lo,21},{4,5,lo,22},{6,7,lo,23},
                      {2,4,hi,24},{5,1,hi,25},{4,2,hi,26}},0));
    // More than one component but no crossing edges: all compact IDs become 0.
    // The n-pass still occurs; the exact reserved/output edge count stays zero.
    orders(problem(6,{{0,1,0,10},{2,3,0,11},{4,5,0,12},{5,5,hi,13}},0));
    // One selected component: early return skips composition and charges zero.
    orders(problem(7,{{0,1,5,0},{1,2,4,1},{2,3,3,2},{3,4,2,3},
                      {4,5,1,4},{5,6,0,5}},0));
    // Four active components; reversed/parallel crossing records retain order.
    orders(problem(8,{{0,1,lo,0},{2,3,lo,1},{4,5,lo,2},{6,7,lo,3},
                      {2,1,0,4},{3,4,0,5},{6,5,0,6},{1,2,0,7},
                      {7,0,hi,8}},std::int64_t(hi)+1));
}

void exhaustive_ties() {
    const std::array<std::pair<int,int>,6> pairs{{{0,1},{0,2},{0,3},{1,2},{1,3},{2,3}}};
    for (unsigned code = 0; code < 4096; ++code) {
        unsigned remaining = code;
        std::vector<Edge> edges;
        for (int i = 0; i < 6; ++i) {
            unsigned digit = remaining%4; remaining /= 4;
            if (digit) edges.emplace_back(pairs[i].first,pairs[i].second,int(digit)-2,100-i);
        }
        orders(problem(5,std::move(edges),1001)); // Fifth vertex is an isolate.
    }
}

void generated_multigraphs() {
    const int lo = std::numeric_limits<int>::min(), hi = std::numeric_limits<int>::max();
    const std::array<int,7> costs{{lo,lo+1,-1,0,1,hi-1,hi}};
    for (unsigned seed : {0U,1U,17U,401U,809U,65537U,UINT32_MAX}) {
        std::mt19937 rng(seed);
        for (int n = 2; n <= 34; ++n) {
            std::vector<Edge> edges;
            for (int i = 0; i < 4*n; ++i) {
                int u = int(rng()%unsigned(n)), v = int(rng()%unsigned(n));
                const int cost = costs[rng()%costs.size()];
                // Include both endpoint orientations, ties and parallel edges.
                edges.emplace_back(u,v,cost,(i%2 ? -i : i));
            }
            orders(problem(n+2,std::move(edges),std::int64_t(hi)+1));
        }
    }
}
}  // namespace

int main() {
    try {
        key_boundaries(); fixed_cases(); composition_cases(); exhaustive_ties(); generated_multigraphs();
        require(graph_cases == 13011 && key_pairs == 784, "fixture coverage changed");
        require(compose_calls >= graph_cases && compose_calls <= 101481
                && kernel_calls == 6*compose_calls, "kernel/round coverage changed");
        std::cout << "PASS compose_quotient_map graph_cases=" << graph_cases << " kernel_calls=" << kernel_calls
                  << " key_pairs=" << key_pairs << " compose_calls=" << compose_calls
                  << " compose_vertices=" << compose_vertices << " all_fields=65\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
