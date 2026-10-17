// Valid-input in-place quotient oracle. The 56 original graph fixtures and their
// order/seed schedule come from the frozen full-MSF suite; one explicit
// two-contraction terminal fixture is added. No timing comparison is made.
#include "observation.hpp"
#include "benchmark/work_metrics.hpp"
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>
#ifndef KKT_ENABLE_WORK_STATS
#error "Inplace oracle requires WORK"
#endif
#ifndef KKT_ENABLE_PHASE_STATS
#error "Inplace oracle requires PHASE"
#endif
#ifdef NDEBUG
#error "In-place solver oracle requires assertions"
#endif
static_assert(benchmark_work::field_count==65, "Review work schema");
static_assert(kkt_phase::names.size()==20, "Review phase schema");
namespace {
std::size_t solver_cases=0;
bool empty_case=false,first_terminal=false,second_terminal=false,recursive_case=false;
void require(bool condition,const std::string& message) {
    if(!condition)throw std::runtime_error(message);
}
void same_stats(const kkt_work::WorkStats& a,const kkt_work::WorkStats& b) {
    for(const auto& field:benchmark_work::fields)
        require(a.*field.member==b.*field.member,std::string("work differs: ")+field.name);
}
void same_calls(const kkt_phase::Stats& a,const kkt_phase::Stats& b) {
    for(std::size_t i=0;i<kkt_phase::names.size();++i)
        require(a.phases[i].calls==b.phases[i].calls,std::string("phase entries differ: ")+kkt_phase::names[i]);
}
std::unordered_set<int> sorted_oracle(const problem& input) {
    auto edges = input.graph_edges;
    std::sort(edges.begin(), edges.end(), [](const Edge& a, const Edge& b) { return a.cost < b.cost; });
    std::vector<int> labels(input.num_vertices);
    std::iota(labels.begin(), labels.end(), 0);
    std::unordered_set<int> result;
    for (const Edge& edge : edges) {
        const int first = labels[edge.from], second = labels[edge.to];
        if (first == second) continue;
        for (int& label : labels) if (label == second) label = first;
        result.insert(edge.id);
    }
    return result;
}

void check_solver(problem input,int fixture,int order,unsigned seed) {
    (void)order;
    const auto expected=sorted_oracle(input);
    const auto before=input.graph_edges;
    const auto vertices=input.num_vertices;
    const auto metadata=input.max_edge_id;
    const auto reference=observe_reference_quotient(input,seed);
    require(input.graph_edges==before && input.num_vertices==vertices && input.max_edge_id==metadata,
            "reference changed input");
    const auto candidate=observe_consumed_quotient(input,seed);
    require(input.graph_edges==before && input.num_vertices==vertices && input.max_edge_id==metadata,
            "candidate changed input");
    require(reference.selected_sequence==candidate.selected_sequence,"selected ID order differs");
    require(reference.final_rng==candidate.final_rng,"complete final random-engine state differs");
    const std::unordered_set<int> internal_ids(reference.selected_sequence.begin(),reference.selected_sequence.end());
    require(internal_ids.size()==reference.selected_sequence.size(),"duplicate selected IDs");
    require(internal_ids==expected && reference.public_ids==expected && candidate.public_ids==expected,
            "private/public result differs from independent sorted-label MSF oracle");
    same_stats(reference.work,candidate.work);same_stats(reference.public_work,candidate.public_work);
    same_calls(reference.phases,candidate.phases);same_calls(reference.public_phases,candidate.public_phases);
    require(reference.work.current_depth==0 && reference.public_work.current_depth==0,"unfinished recursion accounting");
    if(fixture==0)require(reference.work.root_after_two_vertices==4 && reference.work.root_after_two_edges==96
                        && reference.work.verifier_edges>0,"selected retained parent discriminator");
    empty_case|=input.graph_edges.empty();
    first_terminal|=reference.work.contraction_calls==1;
    second_terminal|=reference.work.contraction_calls==2 && reference.work.sampling_calls==0;
    recursive_case|=reference.work.sampling_calls>0;
    ++solver_cases;
}

void solver_tests() {
    std::vector<problem> fixtures;
    std::vector<Edge> hierarchy;
    for (int v = 1; v < 16; ++v) {
        int level = 0;
        for (int x = v; x % 2 == 0; x /= 2) ++level;
        hierarchy.emplace_back(v - 1, v, level * 16 + v, hierarchy.size());
    }
    for (int u = 0; u < 16; ++u) for (int v = u + 2; v < 16; ++v) {
        const int id = static_cast<int>(hierarchy.size());
        hierarchy.emplace_back(u, v, 1000 + id, id);
    }
    fixtures.emplace_back(16, hierarchy);
    auto signed_hierarchy = hierarchy;
    for (Edge& edge : signed_hierarchy) edge.cost += std::numeric_limits<int>::min();
    signed_hierarchy.front().cost = std::numeric_limits<int>::min();
    signed_hierarchy.back().cost = std::numeric_limits<int>::max();
    fixtures.emplace_back(16, signed_hierarchy);
    fixtures.emplace_back(0, std::vector<Edge>{});
    fixtures.emplace_back(1, std::vector<Edge>{});
    fixtures.emplace_back(17, std::vector<Edge>{});
    fixtures.emplace_back(2, std::vector<Edge>{{0, 1, -3, -1}, {1, 0, 4, 8}});
    std::mt19937 rng(156842);
    for (int trial = 0; trial < 50; ++trial) {
        const int n = 4 + static_cast<int>(rng() % 64);
        const int m = 8 + static_cast<int>(rng() % (n * 10));
        std::vector<int> costs(m);
        std::iota(costs.begin(), costs.end(), -m / 2);
        std::shuffle(costs.begin(), costs.end(), rng);
        std::vector<Edge> edges;
        for (int i = 0; i < m; ++i) {
            // Some fixtures have two separate components plus isolates.
            const int size = trial % 2 ? n : n / 2;
            const int offset = trial % 2 || i % 2 ? 0 : n / 2;
            int u = static_cast<int>(rng() % size), v = static_cast<int>(rng() % (size - 1));
            if (v >= u) ++v;
            edges.emplace_back(offset + u, offset + v, costs[i], i);
        }
        fixtures.emplace_back(n + 2, edges);
    }
    fixtures.emplace_back(4, std::vector<Edge>{{0,1,1,0},{2,3,2,1},{1,2,3,2}});
    const std::vector<unsigned> seeds{0, 1, 2, 17, 401, 809, 65537, std::numeric_limits<unsigned>::max()};
    for (std::size_t f = 0; f < fixtures.size(); ++f) {
        problem input = fixtures[f];
        for (int order = 0; order < 3; ++order) {
            if (order == 1) std::reverse(input.graph_edges.begin(), input.graph_edges.end());
            if (order == 2) {
                std::shuffle(input.graph_edges.begin(), input.graph_edges.end(), rng);
                for (std::size_t i = 0; i < input.graph_edges.size(); ++i) {
                    Edge& edge = input.graph_edges[i];
                    std::swap(edge.from, edge.to);
                    edge.id = i == 0 ? std::numeric_limits<int>::min() :
                        i == 1 ? std::numeric_limits<int>::max() : -static_cast<int>(i) * 100003;
                }
                input.max_edge_id = std::numeric_limits<std::int64_t>::max();
            }
            for (unsigned seed : seeds) check_solver(input, static_cast<int>(f), order, seed);
        }
    }
}
} // namespace
int main() {
    try {
        solver_tests();
        require(solver_cases==1368 && empty_case && first_terminal && second_terminal && recursive_case,
                "incomplete in-place quotient fixture/branch coverage");
        std::cout<<"PASS inplace_quotient fixtures=57 orders=3 seeds=8 cases=1368 api_paths=2 work_fields=65 phase_fields=20 rng_state=exact input_immutable=true\n";
        return 0;
    } catch(const std::exception& error) {
        std::cerr<<"FAIL: "<<error.what()<<'\n';return 1;
    }
}
