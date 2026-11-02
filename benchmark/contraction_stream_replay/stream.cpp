#include "stream.hpp"
namespace contraction_stream {
// Exact map_checksum accumulation/mix, with predecoded component endpoints.
// The same 16-byte Edge stream is read once; map/degree pointers are unused.
__attribute__((noinline)) std::size_t stream_checksum(const Edge* edges,std::size_t total_edges,
                                                    const int*,int*) {
    std::uint64_t from_sum=0,to_sum=0;
    for(std::size_t i=0;i<total_edges;++i) {
        from_sum+=static_cast<unsigned>(edges[i].from);
        to_sum+=static_cast<unsigned>(edges[i].to);
    }
    return contraction_dependency::combine_sums(from_sum,to_sum);
}
}
