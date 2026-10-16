// Prepared source only. driver/diagnostic.cpp is an exact accepted snapshot.
// This TU includes the recorder, never the private depth_lca definition.
#include "after/common/lca_branch_diagnostic.hpp"
#define main kkt_lca_original_diagnostic_main
#include "driver/diagnostic.cpp"
#undef main

#ifndef KKT_ENABLE_WORK_STATS
#error "The branch diagnostic wrapper requires the accepted work profile"
#endif
#if defined(KKT_ENABLE_PHASE_STATS) || defined(KKT_SCALING_ALLOCATIONS)
#error "Branch observations must not be mixed into a timed diagnostic profile"
#endif

namespace branch_wrapper {
template<std::size_t N>
void array_json(const std::array<std::uint64_t,N>& values) {
    std::cout << '[';
    for (std::size_t i = 0; i < N; ++i) { if (i) std::cout << ','; std::cout << values[i]; }
    std::cout << ']';
}
void output(const kkt_lca_diagnostic::Stats& counts, char** argv) {
    // All values were validated by the unchanged driver before success.
    std::cout << "{\"schema\":\"kkt_lca_branch_sidecar_v1\",\"validation\":\"observed\","
                 "\"aggregation\":\"whole_invocation\",\"solver_calls\":2,\"warmups\":1,"
                 "\"repetitions\":1,\"includes_warmup\":true,\"timing_usable\":false,"
                 "\"family\":\"" << argv[1] << "\",\"n\":" << std::stoull(argv[2])
              << ",\"graph_seed\":" << std::stoull(argv[3])
              << ",\"sampling_seed\":" << std::stoull(argv[4]) << ",\"buckets\":[";
    for (std::size_t i = 0; i < counts.by_vertex_log2.size(); ++i) {
        if (i) std::cout << ',';
        const auto& b = counts.by_vertex_log2[i];
        std::cout << "{\"vertex_log2\":" << i << ",\"builds\":" << b.builds
                  << ",\"vertices\":" << b.vertices << ",\"euler_entries\":" << b.euler_entries
                  << ",\"sparse_cells\":" << b.sparse_cells << ",\"queries\":";
        array_json(b.queries); std::cout << ",\"query_weighted_vertices\":";
        array_json(b.query_weighted_vertices); std::cout << ",\"query_weighted_euler_entries\":";
        array_json(b.query_weighted_euler_entries); std::cout << ",\"query_weighted_sparse_cells\":";
        array_json(b.query_weighted_sparse_cells); std::cout << ",\"middle_levels\":";
        array_json(b.middle_levels); std::cout << '}';
    }
    std::cout << "]}\n" << std::flush;
}
} // namespace branch_wrapper

int main(int argc, char** argv) {
    try {
        if (argc != 6 || std::string(argv[5]) != "1") {
            std::cerr << "branch diagnostic requires the unchanged driver's five arguments and repetitions=1\n";
            return 2;
        }
        kkt_lca_diagnostic::Stats counts;
        int status = 1;
        {
            kkt_lca_diagnostic::ScopedStats scope(counts);
            status = kkt_lca_original_diagnostic_main(argc,argv);
        }
        if (status != 0) return status;
        if (kkt_lca_diagnostic::active != nullptr) {
            std::cerr << "branch diagnostic recorder leaked\n"; return 2;
        }
        branch_wrapper::output(counts,argv);
        return std::cout ? 0 : 2;
    } catch (const std::exception& error) {
        std::cerr << "branch wrapper: " << error.what() << '\n'; return 2;
    }
}
