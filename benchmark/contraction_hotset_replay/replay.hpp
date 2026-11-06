#pragma once
#include "../contraction_dependency_replay/kernels.hpp"
#include "../contraction_address_replay/trace.hpp"
#include "../contraction_stream_replay/stream.hpp"
#include <algorithm>
#include <numeric>

namespace contraction_hotset {
using contraction_replay::Trace;
using contraction_replay::require;
using Kernel=contraction_replay::Kernel;
struct Spec { const char* name; Kernel function; bool decoded; };
inline const Spec specs[]={{"map_only",contraction_dependency::map_checksum,false},
    {"stream",contraction_stream::stream_checksum,true}};
struct Replay {
    const Trace& trace;
    std::vector<Edge> edges;
    std::vector<int> map,degree,physical_of,logical_at,hot;
    std::vector<std::uint64_t> incidence;
    std::uint64_t from_sum=0,to_sum=0,expected_checksum=0,hot_loads=0;
    explicit Replay(const Trace& t):trace(t),edges(t.original.graph_edges),
      map(t.original.num_vertices,0),degree(t.components,0),physical_of(t.original.num_vertices),
      logical_at(t.original.num_vertices),incidence(t.original.num_vertices,0) {
        const int n=t.original.num_vertices;
        for(const auto& e:t.original.graph_edges) {
            ++incidence[e.from];++incidence[e.to];
            from_sum+=static_cast<unsigned>(t.component[e.from]);
            to_sum+=static_cast<unsigned>(t.component[e.to]);
        }
        // For the leaf fixture, degree >1 identifies exactly the star centers.
        // Stable label order within each group changes no input or kernel order.
        for(int v=0;v<n;++v)if(incidence[v]>1) { hot.push_back(v);hot_loads+=incidence[v]; }
        int next=0;
        for(int v:hot)logical_at[next++]=v;
        for(int v=0;v<n;++v)if(incidence[v]<=1)logical_at[next++]=v;
        require(next==n,"partition lost a vertex");
        for(int p=0;p<n;++p)physical_of[logical_at[p]]=p;
        validate_permutation();
        expected_checksum=from_sum*UINT64_C(0x9e3779b97f4a7c15)^((to_sum<<17)|(to_sum>>47));
    }
    void validate_permutation() const {
        const int n=trace.original.num_vertices;
        require(physical_of.size()==std::size_t(n) && logical_at.size()==std::size_t(n),"permutation length");
        for(int v=0;v<n;++v)require(physical_of[v]>=0 && physical_of[v]<n && logical_at[physical_of[v]]==v,"bijection failure");
    }
    void prepare(bool packed,bool decoded) {
        validate_permutation();
        // Both placements write exactly n map slots in ascending physical order.
        for(int p=0;p<trace.original.num_vertices;++p)map[p]=trace.component[packed?logical_at[p]:p];
        std::uint64_t a=0,b=0;
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& src=trace.original.graph_edges[i];
            const int from=trace.component[src.from],to=trace.component[src.to];
            a+=static_cast<unsigned>(from);b+=static_cast<unsigned>(to);
            edges[i]=src;
            edges[i].from=decoded?from:(packed?physical_of[src.from]:src.from);
            edges[i].to=decoded?to:(packed?physical_of[src.to]:src.to);
        }
        require(a==from_sum && b==to_sum,"setup component oracle");
        std::fill(degree.begin(),degree.end(),0);
    }
    void validate(bool packed,const Spec& spec,std::size_t result) const {
        require(result==expected_checksum,"kernel checksum oracle");
        validate_permutation();
        for(int d:degree)require(d==0,"degree mutation");
        for(int p=0;p<trace.original.num_vertices;++p)
            require(map[p]==trace.component[packed?logical_at[p]:p],"map mutation");
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& a=trace.original.graph_edges[i];const auto& b=edges[i];
            const int from=spec.decoded?trace.component[a.from]:(packed?physical_of[a.from]:a.from);
            const int to=spec.decoded?trace.component[a.to]:(packed?physical_of[a.to]:a.to);
            require(b.from==from && b.to==to && b.cost==a.cost && b.id==a.id,"encoded edge order/value mutation");
            if(!spec.decoded)require(map[b.from]==trace.component[a.from] && map[b.to]==trace.component[a.to],"per-edge decoded value oracle");
        }
        require(contraction_replay::fingerprint(trace.original.graph_edges,trace.original.num_vertices)==trace.input_fingerprint,"original graph mutation");
    }
    struct Footprint { std::size_t lines=0,pages=0,span=0;std::uintptr_t first=0,last=0; };
    Footprint footprint(bool packed,std::size_t line,std::size_t page) const {
        Footprint f;
        std::vector<std::uintptr_t> lines,pages;
        const auto base=reinterpret_cast<std::uintptr_t>(map.data());
        for(int v:hot) {
            const auto address=base+sizeof(int)*std::size_t(packed?physical_of[v]:v);
            if(lines.empty())f.first=f.last=address;
            else { f.first=std::min(f.first,address);f.last=std::max(f.last,address); }
            lines.push_back(address/line);pages.push_back(address/page);
        }
        auto count=[](std::vector<std::uintptr_t>& v) { std::sort(v.begin(),v.end());return std::size_t(std::unique(v.begin(),v.end())-v.begin()); };
        f.lines=count(lines);f.pages=count(pages);f.span=hot.empty()?0:std::size_t(f.last-f.first)+sizeof(int);return f;
    }
};
}
