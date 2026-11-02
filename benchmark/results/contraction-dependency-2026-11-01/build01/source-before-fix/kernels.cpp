#include "kernels.hpp"
namespace contraction_dependency {
// Map and degree storage are disjoint. Preserve the scalar update order exactly.
// The tail participates in the same two waves; no second full-input pass exists.
__attribute__((noinline)) std::size_t degree_tile8(const Edge* edges,std::size_t total_edges,
                                                const int* map,int* degree) {
    std::size_t crossing=0;
    for(std::size_t begin=0;begin<total_edges;) {
        const auto count=total_edges-begin<8?total_edges-begin:8;
        int from[8],to[8];
        for(std::size_t j=0;j<count;++j) {
            const Edge& e=edges[begin+j];from[j]=map[e.from];to[j]=map[e.to];
        }
        for(std::size_t j=0;j<count;++j)if(from[j]!=to[j]) {
            ++degree[from[j]];++degree[to[j]];++crossing;
        }
        begin+=count;
    }
    return crossing;
}
// Two observable unsigned sum chains; mixing is once after the pass, not per load.
// This is a separate access control, not a subtraction estimate of map cost.
__attribute__((noinline)) std::size_t map_checksum(const Edge* edges,std::size_t total_edges,
                                                 const int* map,int*) {
    std::uint64_t from_sum=0,to_sum=0;
    for(std::size_t i=0;i<total_edges;++i) {
        from_sum+=static_cast<unsigned>(map[edges[i].from]);
        to_sum+=static_cast<unsigned>(map[edges[i].to]);
    }
    return combine_sums(from_sum,to_sum);
}
// Same 16-byte Edge stream; endpoints are already logical components.
// The map argument is intentionally unused. Both placement labels are controls.
__attribute__((noinline)) std::size_t degree_predecoded(const Edge* edges,std::size_t total_edges,
                                                       const int*,int* degree) {
    std::size_t crossing=0;
    for(std::size_t i=0;i<total_edges;++i) {
        const int from=edges[i].from,to=edges[i].to;
        if(from!=to) { ++degree[from];++degree[to];++crossing; }
    }
    return crossing;
}
}
