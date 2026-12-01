#include "fkkt_repo_adapters.hpp"

#include "boruvka/boruvka.hpp"
#include "kkt/kkt.hpp"
#include "kruskal/kruskal.hpp"
#include "prim/prim.hpp"

#include <chrono>

namespace repo_adapters {

namespace {
using Clock = std::chrono::steady_clock;

double seconds(Clock::time_point start, Clock::time_point finish) {
    return std::chrono::duration<double>(finish - start).count();
}

template <class Function>
double run_tuple_solver(Function solver, const TupleGraph& graph, int n, std::vector<int>& ids) {
    const auto start = Clock::now();
    const TupleGraph tree = solver(graph, n);
    const auto finish = Clock::now();
    ids.clear();
    ids.reserve(tree.size());
    for (const auto& edge : tree) ids.push_back(std::get<3>(edge));
    return seconds(start, finish);
}
}  // namespace

double kkt(const TupleGraph& graph, int n, unsigned int seed, std::vector<int>& ids) {
    const auto start = Clock::now();
    const auto result = [&] {
        problem input(n, graph);
        return ::kkt(input, seed);
    }();
    const auto finish = Clock::now();
    ids.assign(result.begin(), result.end());
    return seconds(start, finish);
}

double kruskal(const TupleGraph& graph, int n, std::vector<int>& ids) {
    return run_tuple_solver(::kruskal, graph, n, ids);
}

double prim(const TupleGraph& graph, int n, std::vector<int>& ids) { return run_tuple_solver(::prim, graph, n, ids); }

double boruvka(const TupleGraph& graph, int n, std::vector<int>& ids) {
    return run_tuple_solver(::boruvka, graph, n, ids);
}

}  // namespace repo_adapters
