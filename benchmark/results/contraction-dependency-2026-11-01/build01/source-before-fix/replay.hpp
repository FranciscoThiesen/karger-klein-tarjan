#pragma once
#include "kernels.hpp"
#include "../contraction_address_replay/trace.hpp"
namespace contraction_dependency {
using contraction_replay::require;
using contraction_replay::Trace;
struct Spec { const char* name;Kernel function;bool decoded;bool checksum; };
inline const Spec specs[]={{"scalar",contraction_replay::degree_pass,false,false},
    {"tile8",degree_tile8,false,false},{"map_only",map_checksum,false,true},
    {"predecoded",degree_predecoded,true,false}};
static_assert(sizeof(std::size_t)==8 && sizeof(Edge)==16,"64-bit result / 16-byte Edge required");
struct Replay:contraction_replay::Replay {
    std::uint64_t expected_checksum=0,from_sum=0,to_sum=0;
    explicit Replay(const Trace& t):contraction_replay::Replay(t) {
        // Independent oracle uses the immutable logical trace, not encoded inputs.
        for(const auto& e:t.original.graph_edges) {
            from_sum+=static_cast<unsigned>(t.component[e.from]);
            to_sum+=static_cast<unsigned>(t.component[e.to]);
        }
        expected_checksum=from_sum*UINT64_C(0x9e3779b97f4a7c15)^((to_sum<<17)|(to_sum>>47));
    }
    void prepare(int stride,bool decoded) {
        require(stride==1 || stride==16,"invalid map stride");
        for(int v=0;v<trace.original.num_vertices;++v)map[std::size_t(stride)*v]=trace.component[v];
        std::uint64_t a=0,b=0;
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& original=trace.original.graph_edges[i];
            const int from=trace.component[original.from],to=trace.component[original.to];
            a+=static_cast<unsigned>(from);b+=static_cast<unsigned>(to);
            edges[i]=original;
            edges[i].from=decoded?from:stride*original.from;
            edges[i].to=decoded?to:stride*original.to;
        }
        // All arms perform the same logical source-component reads during setup.
        require(a==from_sum && b==to_sum,"setup component oracle");
        std::fill(degree.begin(),degree.end(),0);
    }
    void validate(int stride,const Spec& spec,std::size_t got) const {
        require(got==(spec.checksum?expected_checksum:trace.crossings),"kernel result oracle");
        for(std::size_t c=0;c<degree.size();++c)
            require(degree[c]==(spec.checksum?0:trace.expected_degree[c]),"degree vector oracle");
        for(int v=0;v<trace.original.num_vertices;++v)
            require(map[std::size_t(stride)*v]==trace.component[v],"map mutation");
        for(std::size_t i=0;i<edges.size();++i) {
            const auto& a=trace.original.graph_edges[i];const auto& b=edges[i];
            require(b.from==(spec.decoded?trace.component[a.from]:stride*a.from) &&
                    b.to==(spec.decoded?trace.component[a.to]:stride*a.to) &&
                    b.cost==a.cost && b.id==a.id,"encoded edge order/value mutation");
        }
    }
};
}
