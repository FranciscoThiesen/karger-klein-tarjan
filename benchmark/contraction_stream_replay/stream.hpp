#pragma once
#include "../contraction_dependency_replay/kernels.hpp"
namespace contraction_stream {
std::size_t stream_checksum(const Edge*,std::size_t,const int*,int*);
}
