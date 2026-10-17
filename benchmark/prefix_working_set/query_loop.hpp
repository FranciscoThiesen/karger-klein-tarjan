#ifndef KKT_PREFIX_WORKING_SET_LOOP_HPP
#define KKT_PREFIX_WORKING_SET_LOOP_HPP
#include <cstddef>
#include <cstdint>
namespace verifier_detail { class prefix_label_depth_lca; }
struct QueryPair { int left, right; };
static_assert(sizeof(QueryPair) == 8, "The endpoint stream must use eight bytes per pair");
// Separate translation unit, no LTO: callers cannot specialize this loop for
// the tree geometry. The production inline method remains inlineable here.
__attribute__((noinline)) std::uint64_t query_loop(
    const verifier_detail::prefix_label_depth_lca&, const QueryPair*, std::size_t);
#endif
