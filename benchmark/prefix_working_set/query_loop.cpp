#include "query_loop.hpp"
#include "verifier/experimental_prefix_label_depth.hpp"
#if defined(NDEBUG) || defined(KKT_ENABLE_WORK_STATS) || defined(KKT_ENABLE_PHASE_STATS)
#error "This diagnostic requires assertions and no work/phase instrumentation"
#endif
__attribute__((noinline)) std::uint64_t query_loop(
    const verifier_detail::prefix_label_depth_lca& lca,
    const QueryPair* pairs, std::size_t count) {
    std::uint64_t sum = 0;
    for (std::size_t i = 0; i < count; ++i)
        sum += static_cast<std::uint64_t>(lca.query_depth(pairs[i].left, pairs[i].right));
    return sum;
}
