// Adapter for ParlayLib's filter-Kruskal example (examples/filter_kruskal.h).
#include "filter_kruskal.h"

#include "benchmark/external/external_baselines.hpp"

namespace external_baselines {

struct ParlayInput {
    edges<int, float> list;
    long n;
};

ParlayInput* parlay_prepare(int n, const Edge* e, std::size_t m) {
    edges<int, float> list(m);
    for (std::size_t i = 0; i < m; ++i) list[i] = std::make_tuple(e[i].from, e[i].to, static_cast<float>(e[i].cost));
    return new ParlayInput{std::move(list), n};
}

std::vector<int> parlay_filter_kruskal(ParlayInput* input) {
    const parlay::sequence<long> chosen = min_spanning_forest(input->list, input->n);
    std::vector<int> ids(chosen.size());
    for (std::size_t i = 0; i < chosen.size(); ++i) ids[i] = static_cast<int>(chosen[i]);
    return ids;
}

void parlay_release(ParlayInput* input) { delete input; }

}  // namespace external_baselines
