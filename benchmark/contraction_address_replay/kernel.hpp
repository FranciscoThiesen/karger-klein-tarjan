#pragma once
#include "selected/common/edge.hpp"
#include <cstddef>
namespace contraction_replay {
using Kernel=std::size_t(*)(const Edge*,std::size_t,const int*,int*);
std::size_t degree_pass(const Edge* edges,std::size_t total_edges,const int* super_node_id,int* super_node_degree);
}
