#pragma once
#include "kernel.hpp"
#include "selected/kkt/experimental_multigraph_contraction.hpp"
#include "selected/benchmark/core_attachment_fixtures.hpp"
#include "selected/benchmark/crossover_fixtures.hpp"
#include <numeric>
#include <stdexcept>

namespace contraction_replay {
inline void require(bool ok,const char* message) { if(!ok)throw std::runtime_error(message); }
inline void hash_int(std::uint64_t& h,int x) {
    for(unsigned k=0;k<32;k+=8) { h^=(static_cast<std::uint32_t>(x)>>k)&255u;h*=UINT64_C(1099511628211); }
}
inline std::uint64_t fingerprint(const std::vector<Edge>& edges,int n,bool weighted=true) {
    std::uint64_t h=UINT64_C(14695981039346656037);hash_int(h,n);
    for(const auto& e:edges) { hash_int(h,e.from);hash_int(h,e.to);if(weighted)hash_int(h,e.cost);hash_int(h,e.id); }return h;
}
inline std::uint64_t int_fingerprint(const std::vector<int>& values) {
    std::uint64_t h=UINT64_C(14695981039346656037);for(int x:values)hash_int(h,x);return h;
}
struct DSU {
    std::vector<int> parent,size;
    explicit DSU(int n):parent(n),size(n,1) { std::iota(parent.begin(),parent.end(),0); }
    int find(int v) { while(parent[v]!=v) { parent[v]=parent[parent[v]];v=parent[v]; }return v; }
    void join(int a,int b) { a=find(a);b=find(b);if(a==b)return;if(size[a]<size[b])std::swap(a,b);parent[b]=a;size[a]+=size[b]; }
};
struct Trace {
    problem original;
    std::vector<int> component,expected_degree;
    int components=0,active_components=0;
    std::size_t crossings=0,selected_count=0;
    std::uint64_t selected_fingerprint=0,quotient_fingerprint=0,input_fingerprint=0,topology_fingerprint=0;
    explicit Trace(problem input):original(std::move(input)) {
        const int n=original.num_vertices;const auto m=original.graph_edges.size();
        require(n>=0 && n<=(1<<20) && m<=std::size_t(INT32_MAX),"trace domain");
        component.assign(n,-1);
        input_fingerprint=fingerprint(original.graph_edges,n);topology_fingerprint=fingerprint(original.graph_edges,n,false);
        // Fixed fixture IDs are unique contiguous0..m-1; no edge.id is used as a tie position.
        std::vector<int> positions(m,-1);
        for(std::size_t i=0;i<m;++i) {
            const auto& e=original.graph_edges[i];require(e.from>=0 && e.from<n && e.to>=0 && e.to<n && e.id>=0 && std::size_t(e.id)<m,"fixture edge domain");
            require(positions[e.id]==-1,"duplicate fixture ID");positions[e.id]=static_cast<int>(i);
        }
        const auto production=kkt_experiment::retain_parallel_step_compose_quotient_map(original);
        selected_count=production.first.size();selected_fingerprint=int_fingerprint(production.first);
        DSU dsu(n);std::vector<bool> selected_seen(m,false);
        for(int id:production.first) {
            require(id>=0 && std::size_t(id)<m && !selected_seen[id],"selected ID domain/uniqueness");selected_seen[id]=true;
            const auto& e=original.graph_edges[positions[id]];dsu.join(e.from,e.to);
        }
        std::vector<int> root_id(n,-1);
        for(int v=0;v<n;++v) { const int root=dsu.find(v);if(root_id[root]<0)root_id[root]=components++;component[v]=root_id[root]; }
        expected_degree.assign(components,0);
        for(const auto& e:original.graph_edges) {
            const auto from=component[e.from],to=component[e.to];
            if(from!=to) { ++expected_degree[from];++expected_degree[to];++crossings; }
        }
        std::vector<int> compact(components,-1);
        for(int c=0;c<components;++c)if(expected_degree[c])compact[c]=active_components++;
        require(production.second.max_edge_id==original.max_edge_id && production.second.num_vertices==active_components &&
                production.second.graph_edges.size()==crossings,"production quotient cardinality/metadata mismatch");
        std::size_t at=0;
        for(const auto& e:original.graph_edges) {
            const int a=component[e.from],b=component[e.to];if(a==b)continue;
            require(compact[a]>=0 && compact[b]>=0,"crossing touches inactive component");
            const Edge expected(std::min(compact[a],compact[b]),std::max(compact[a],compact[b]),e.cost,e.id);
            require(production.second.graph_edges[at++]==expected,"ordered production quotient mismatch");
        }
        quotient_fingerprint=fingerprint(production.second.graph_edges,production.second.num_vertices);
        require(fingerprint(original.graph_edges,n)==input_fingerprint,"production helper mutated input");
        // production quotient, selected IDs, DSU and ID lookup die before replay allocations/timing.
    }
    bool eligible() const { return components>1; }
};
struct Replay {
    const Trace& trace;
    std::vector<Edge> edges;
    std::vector<int> map,degree;
    explicit Replay(const Trace& t):trace(t),edges(t.original.graph_edges),map(16*std::size_t(t.original.num_vertices),0),degree(t.components,0) {}
    void encode(int stride) {
        require(stride==1 || stride==16,"invalid map stride");
        for(int v=0;v<trace.original.num_vertices;++v)map[std::size_t(stride)*v]=trace.component[v];
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& src=trace.original.graph_edges[i];edges[i]=src;edges[i].from=stride*src.from;edges[i].to=stride*src.to;
        }
        std::fill(degree.begin(),degree.end(),0);
    }
    void validate(int stride,std::size_t got) const {
        require(got==trace.crossings && degree==trace.expected_degree,"degree vector/crossing oracle mismatch");
        for(int v=0;v<trace.original.num_vertices;++v)require(map[std::size_t(stride)*v]==trace.component[v],"map mutation");
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& a=trace.original.graph_edges[i];const auto& b=edges[i];
            require(b.from==stride*a.from && b.to==stride*a.to && b.cost==a.cost && b.id==a.id,"rewritten edge changed order/values");
        }
    }
};
inline problem fixture(const std::string& family,int n,unsigned seed) {
    require(family=="leaf_hierarchy4" || family=="leaf_shuffled4" || family=="gnm_random","unknown family");
    const int density=family=="gnm_random"?16:32;
    auto tuples=family=="gnm_random"?benchmark_crossover::make_fixture({family,n,density},seed).graph:
        benchmark_attachments::make_fixture({family,n,density,0},seed).graph;
    std::vector<Edge> edges;edges.reserve(tuples.size());for(const auto& e:tuples)edges.emplace_back(e);
    return problem(n,std::move(edges));
}
}
