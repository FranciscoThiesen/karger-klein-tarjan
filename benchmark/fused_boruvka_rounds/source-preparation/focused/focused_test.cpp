// Independent two-round helper oracle; no full-KKT or performance claim.
#include "../after/kkt/experimental_multigraph_contraction.hpp"
#include "oracle_dependencies/benchmark/work_metrics.hpp"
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
#error "two-round focused oracle requires WORK in every TU"
#endif
#ifndef KKT_ENABLE_PHASE_STATS
#error "two-round focused oracle requires PHASE in every TU"
#endif
#ifdef NDEBUG
#error "two-round focused oracle requires assertions enabled"
#endif
namespace {
using Stats = kkt_work::WorkStats;
using Result = std::pair<std::vector<int>, problem>;
using Pair = kkt_experiment::retained_two_step_result;
struct Round { Result first; Stats second; int components; };
std::uint64_t graph_cases=0, key_pairs=0, pair_comparisons=0;
unsigned branch_mask=0, nonterminal_delta_signs=0;
void require(bool value,const std::string& why) { if(!value) throw std::runtime_error(why); }
void same_problem(const problem& a,const problem& b) {
    require(a.num_vertices==b.num_vertices && a.max_edge_id==b.max_edge_id
            && a.graph_edges==b.graph_edges,"quotient/input fields or exact Edge order differ");
}
void same_result(const Pair& a,const Pair& b) {
    require(a.edges1==b.edges1 && a.edges2==b.edges2 && a.second_started==b.second_started,
            "ordered selected IDs or second_started differ");
    same_problem(a.reduced,b.reduced);
}
void same_stats(const Stats& a,const Stats& b) {
    static_assert(sizeof(benchmark_work::fields)/sizeof(benchmark_work::fields[0])==65,"work schema");
    for(const auto& f:benchmark_work::fields)
        require(a.*f.member==b.*f.member,std::string("work field differs: ")+f.name);
}
Stats add_stats(Stats a,const Stats& b) {
    for(const auto& f:benchmark_work::fields) a.*f.member+=b.*f.member;
    return a;
}
void delta(std::uint64_t& value,std::int64_t change) {
    require(value<=std::uint64_t(INT64_MAX),"fixture counter domain");
    const auto result=static_cast<std::int64_t>(value)+change;
    require(result>=0,"negative expected counter");value=static_cast<std::uint64_t>(result);
}
void phase_calls(const kkt_phase::Stats& measured,std::uint64_t contractions,std::uint64_t minima) {
    static_assert(kkt_phase::names.size()==20,"phase schema");
    for(std::size_t i=0;i<kkt_phase::names.size();++i) {
        const auto name=static_cast<kkt_phase::Phase>(i);
        const auto expected=name==kkt_phase::Phase::contraction?contractions:
                            name==kkt_phase::Phase::minimum_scan?minima:0;
        require(measured.phases[i].calls==expected,std::string("phase entries differ: ")+kkt_phase::names[i]);
    }
}
// Independent O(n*m) argmin, selected-edge adjacency/BFS components and stable
// quotient construction. It does not use the production successor-walk code,
// packed encoding, DSU, contraction helper or any MST implementation.
Round oracle(const problem& input) {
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
        return {{ids, problem(0, std::vector<Edge>{}, input.max_edge_id)}, stats, count};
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
    stats.contraction_vertex_visits += static_cast<std::uint64_t>(count)+n;
    stats.contraction_edge_visits += 2ULL*m;
    stats.contraction_output_vertices = new_n;
    stats.contraction_output_edges = quotient.size();
    stats.edge_materializations = quotient.size();
    // Eligibility follows the independent BFS component count above. Even a
    // zero-edge quotient gets this pass when more than one component exists.
    return {{ids, problem(new_n,std::move(quotient),input.max_edge_id)}, stats,
            count};
}

Pair sequential(const problem& input) {
    auto first=kkt_experiment::retain_parallel_step_compose_quotient_map(input);
    if(first.second.graph_edges.empty() || first.second.num_vertices==0)
        return {std::move(first.first),{},std::move(first.second),false};
    auto second=kkt_experiment::retain_parallel_step_compose_quotient_map(first.second);
    return {std::move(first.first),std::move(second.first),std::move(second.second),true};
}
template<class Kernel>
void checked_call(const problem& input,Kernel kernel,const Pair& expected,const Stats& counts,
                  std::uint64_t contractions,std::uint64_t minima) {
    const problem before=input; Stats stats; kkt_phase::Stats phases; Pair result{};
    { kkt_work::ScopedWorkStats work(stats); kkt_phase::Collector phase(phases); result=kernel(input); }
    same_problem(input,before);same_result(result,expected);same_stats(stats,counts);
    phase_calls(phases,contractions,minima);
}
void check(problem input) {
    ++graph_cases;
    const auto first=oracle(input);
    const bool started=!first.first.second.graph_edges.empty() && first.first.second.num_vertices!=0;
    Pair expected{first.first.first,{},first.first.second,false};
    Stats ordinary=first.second;
    int C2=0;
    if(started) {
        const auto second=oracle(first.first.second); C2=second.components;
        expected.edges2=second.first.first;expected.reduced=second.first.second;expected.second_started=true;
        ordinary=add_stats(ordinary,second.second);
    }
    const auto n=std::int64_t(input.num_vertices),m=std::int64_t(input.graph_edges.size());
    const auto C1=std::int64_t(first.components),k1=std::int64_t(first.first.second.num_vertices);
    const auto x1=std::int64_t(first.first.second.graph_edges.size());
    Stats fused=ordinary;
    if(C1<=1) { branch_mask|=1;require(!started,"terminal first component started second"); }
    else if(x1==0) {
        branch_mask|=2;require(!started,"empty first quotient started second");
        delta(fused.contraction_edge_visits,-m);
        delta(fused.contraction_vertex_visits,-n-C1);
        delta(fused.initialized_slots,-C1);
    } else {
        require(started,"nonempty first quotient missed second");
        delta(fused.initialized_slots,-2*k1);delta(fused.edge_materializations,-x1);
        if(C2<=1) {
            branch_mask|=4;delta(fused.contraction_edge_visits,-m-x1);
            delta(fused.contraction_vertex_visits,C1-2*k1-n);
        } else {
            branch_mask|=8;delta(fused.contraction_edge_visits,m-3*x1);
            delta(fused.contraction_vertex_visits,C1-3*k1);
            if(m-3*x1<0)nonterminal_delta_signs|=1;
            if(m-3*x1>0)nonterminal_delta_signs|=2;
        }
    }
    // Explicitly protect the other61 fields, not just the four expected deltas.
    for(const auto& f:benchmark_work::fields) {
        const std::string name=f.name;
        if(name=="contraction_edge_visits" || name=="contraction_vertex_visits"
           || name=="initialized_slots" || name=="edge_materializations") continue;
        require(ordinary.*f.member==fused.*f.member,"unexpected changed-work field");
    }
    checked_call(input,sequential,expected,ordinary,started?2:1,started?2:1);
    checked_call(input,kkt_experiment::retain_parallel_two_steps_compose_quotient_map,
                 expected,fused,1,C1>1?2:1);
    ++pair_comparisons;
}
void orders(const problem& original) {
    check(original);problem reversed=original;
    std::reverse(reversed.graph_edges.begin(),reversed.graph_edges.end());check(reversed);
    problem rotated=original;
    if(!rotated.graph_edges.empty())std::rotate(rotated.graph_edges.begin(),
        rotated.graph_edges.begin()+rotated.graph_edges.size()/2,rotated.graph_edges.end());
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
    // the selected full solver's loop-free/distinct-ID/distinct-weight contract.
    orders(problem(5,{{0,0,lo,7},{0,1,hi,7},{1,1,-1,-8},{2,3,0,0},{2,3,0,lo},
                      {3,2,hi,hi},{4,4,hi,42}},std::numeric_limits<std::int64_t>::max()));
    orders(problem(8,{{0,1,lo,31},{2,3,lo,30},{4,5,lo,29},{6,7,lo,28},
                      {1,2,-1,27},{3,4,-1,26},{5,6,-1,25},{0,7,hi,24},
                      {1,3,0,23},{0,3,0,22},{2,7,hi,21},{6,1,hi,20}},0));
}

void composition_cases() {
    const int lo = std::numeric_limits<int>::min(), hi = std::numeric_limits<int>::max();
    // Inactive components precede, separate and follow active components.
    // Baseline inactive IDs alias zero; fused inactive first/final IDs use -1.
    orders(problem(9,{{1,2,lo,20},{3,3,lo,21},{4,5,lo,22},{6,7,lo,23},
                      {2,4,hi,24},{5,1,hi,25},{4,2,hi,26}},0));
    // More than one component but no crossings: baseline composes n vertices;
    // fusion stops after its virtual-min scan. Both return the empty quotient.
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

void crossing_ratio_cases() {
    // Inactive first IDs precede and separate four active pair components.
    // Second minima join A-B and C-D; the remaining B-C edge survives round2.
    std::vector<Edge> base{{1,2,-4,0},{4,5,-3,1},{6,7,-2,2},{9,10,-1,3},
                           {2,4,10,4},{7,9,11,5},{5,6,20,6}};
    problem high(12,base,1000000000);
    auto a=oracle(high);auto b=oracle(a.first.second);
    require(a.components>1 && b.components>1 && 3*a.first.second.graph_edges.size()>high.graph_edges.size(),
            "high-crossing fixture misses saving branch");
    orders(high);
    for(int i=0;i<20;++i)base.emplace_back(i%2?2:1,i%2?1:2,100+i,100+i);
    problem low(12,std::move(base),1000000000);
    a=oracle(low);b=oracle(a.first.second);
    require(a.components>1 && b.components>1 && !b.first.second.graph_edges.empty()
            && 3*a.first.second.graph_edges.size()<low.graph_edges.size(),
            "low-crossing fixture misses increased-scan branch");
    orders(low);
}
} // namespace
int main() {
    try {
        key_boundaries();fixed_cases();composition_cases();exhaustive_ties();generated_multigraphs();
        require(graph_cases==13011,"legacy fixture schedule changed");
        crossing_ratio_cases();
        require(graph_cases==13017 && pair_comparisons==graph_cases && key_pairs==784,
                "focused fixture coverage changed");
        require(branch_mask==15 && nonterminal_delta_signs==3,"missing branch or scan-loss fixture");
        std::cout<<"PASS two_round_fusion graph_cases=13017 legacy_cases=13011 extra_cases=6"
                    " pair_comparisons=13017 key_pairs=784 branches=4 scan_delta_signs=2"
                    " work_fields=65 changed_fields=4 phase_fields=20\n";
    } catch(const std::exception& error) { std::cerr<<error.what()<<'\n';return 1; }
}
