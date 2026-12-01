// Adapter for PBBS's serial minimum spanning forest (bench/serialMST.C).
// That file is compiled unmodified and linked in; this one only converts types.
#include "benchmarks/minSpanningForest/bench/MST.h"

#include "benchmark/external/external_baselines.hpp"

namespace external_baselines {

struct PbbsInput {
    wghEdgeArray<vertexId, edgeWeight> graph;
};

PbbsInput* pbbs_prepare(int n, const Edge* edges, std::size_t m) {
    parlay::sequence<wghEdge<vertexId, edgeWeight>> list(m);
    for (std::size_t i = 0; i < m; ++i)
        list[i] = wghEdge<vertexId, edgeWeight>(edges[i].from, edges[i].to, static_cast<edgeWeight>(edges[i].cost));
    return new PbbsInput{wghEdgeArray<vertexId, edgeWeight>(std::move(list), n)};
}

std::vector<int> pbbs_serial_mst(PbbsInput* input) {
    const parlay::sequence<edgeId> chosen = mst(input->graph);
    std::vector<int> ids(chosen.size());
    for (std::size_t i = 0; i < chosen.size(); ++i) ids[i] = static_cast<int>(chosen[i]);
    return ids;
}

void pbbs_release(PbbsInput* input) { delete input; }

}  // namespace external_baselines
