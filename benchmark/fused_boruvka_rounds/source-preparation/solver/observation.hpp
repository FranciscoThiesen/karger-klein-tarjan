#ifndef KKT_FUSED_BORUVKA_OBSERVATION_HPP
#define KKT_FUSED_BORUVKA_OBSERVATION_HPP
#include "kkt/kkt.hpp"
#include "common/phase_stats.hpp"
#include <random>

struct FusedObservation {
    std::vector<int> selected_sequence;
    std::mt19937 final_rng;
    std::unordered_set<int> public_ids;
    kkt_work::WorkStats work;
    kkt_phase::Stats phases;
    kkt_work::WorkStats public_work;
    kkt_phase::Stats public_phases;
};
FusedObservation observe_reference_fusion(problem&, unsigned);
FusedObservation observe_fused_rounds(problem&, unsigned);
#endif
