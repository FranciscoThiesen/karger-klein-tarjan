// Compile this observation TU twice, consistently with WORK+PHASE and the
// selected prefix parent flags. Only the candidate gets both test/candidate
// macros. Private recursion remains visible without adding a production API.
#if defined(KKT_INPLACE_TEST_CANDIDATE) != defined(KKT_EXPERIMENT_INPLACE_QUOTIENT)
#error "Inplace observation/candidate dispatch macros must agree"
#endif
#ifndef KKT_ENABLE_WORK_STATS
#error "Inplace observation requires WORK"
#endif
#ifndef KKT_ENABLE_PHASE_STATS
#error "Inplace observation requires PHASE"
#endif
#ifdef KKT_INPLACE_TEST_CANDIDATE
#define boruvka_step consumed_boruvka_step
#define remove_isolated_vertices consumed_remove_isolated_vertices
#define get_solution_cost consumed_get_solution_cost
#define get_mst_edges_from_problem consumed_get_mst_edges_from_problem
#define random_sampling consumed_random_sampling
#define kkt consumed_public_kkt
#else
#define boruvka_step reference_boruvka_step
#define remove_isolated_vertices reference_remove_isolated_vertices
#define get_solution_cost reference_get_solution_cost
#define get_mst_edges_from_problem reference_get_mst_edges_from_problem
#define random_sampling reference_random_sampling
#define kkt reference_public_kkt
#endif
#include "kkt/kkt.cpp"
#undef boruvka_step
#undef remove_isolated_vertices
#undef get_solution_cost
#undef get_mst_edges_from_problem
#undef random_sampling
#undef kkt
#include "observation.hpp"

#ifdef KKT_INPLACE_TEST_CANDIDATE
InplaceObservation observe_consumed_quotient(problem& input, unsigned seed)
#else
InplaceObservation observe_reference_quotient(problem& input, unsigned seed)
#endif
{
    InplaceObservation result;
    std::mt19937 rng(seed);
    {
        kkt_work::ScopedWorkStats work(result.work);
        kkt_phase::Collector phase(result.phases);
        kkt_internal(input, rng, result.selected_sequence);
    }
    result.final_rng = rng;
    {
    kkt_work::ScopedWorkStats work(result.public_work);
    kkt_phase::Collector phase(result.public_phases);
#ifdef KKT_INPLACE_TEST_CANDIDATE
    result.public_ids = consumed_public_kkt(input, seed);
#else
    result.public_ids = reference_public_kkt(input, seed);
#endif
    }
    return result;
}
