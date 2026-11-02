#pragma once
#include "../contraction_address_replay/kernel.hpp"
#include <cstdint>
namespace contraction_dependency {
using Kernel=contraction_replay::Kernel;
std::size_t degree_tile8(const Edge*,std::size_t,const int*,int*);
std::size_t map_checksum(const Edge*,std::size_t,const int*,int*);
std::size_t degree_predecoded(const Edge*,std::size_t,const int*,int*);
inline std::uint64_t combine_sums(std::uint64_t a,std::uint64_t b) {
    return a*UINT64_C(0x9e3779b97f4a7c15)^((b<<17)|(b>>47));
}
}
