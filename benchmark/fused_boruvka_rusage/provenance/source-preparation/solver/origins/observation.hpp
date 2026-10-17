#ifndef KKT_INPLACE_QUOTIENT_OBSERVATION_HPP
#define KKT_INPLACE_QUOTIENT_OBSERVATION_HPP
#include "kkt/kkt.hpp"
#include "common/phase_stats.hpp"
#include <random>

struct InplaceObservation {
    std::vector<int> selected_sequence;
    std::mt19937 final_rng;
    std::unordered_set<int> public_ids;
    kkt_work::WorkStats work;
    kkt_phase::Stats phases;
    kkt_work::WorkStats public_work;
    kkt_phase::Stats public_phases;
};
InplaceObservation observe_reference_quotient(problem&, unsigned);
InplaceObservation observe_consumed_quotient(problem&, unsigned);
#endif
