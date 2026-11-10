// Current vector-contract solver, one binary for observed and plain calls.
// The observer changes only the envelope, never production solver objects.
#include "../../kkt/kkt.hpp"
#include "../core_attachment_fixtures.hpp"
#include "../work_metrics.hpp"
#ifndef KKT_ENABLE_WORK_STATS
#include "../prefix_rusage/preparation/rusage_observer.hpp"
#endif
#include <mach/mach_time.h>
#include <unistd.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
void require(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

// Same independent comparison-sort Kruskal/union-by-size oracle and graph
// fingerprint as map_width/oracle.hpp, without importing the narrow-map code.
struct DSU {
    std::vector<int> parent;
    explicit DSU(int n) : parent(n, -1) {}
    int root(int v) {
        while (parent[v] >= 0) {
            if (parent[parent[v]] >= 0) parent[v] = parent[parent[v]];
            v = parent[v];
        }
        return v;
    }
    bool join(int a, int b) {
        a = root(a); b = root(b);
        if (a == b) return false;
        if (parent[a] > parent[b]) std::swap(a, b);
        parent[a] += parent[b]; parent[b] = a;
        return true;
    }
};
std::vector<int> mst_ids(const problem& input) {
    std::vector<std::size_t> order(input.graph_edges.size());
    std::iota(order.begin(), order.end(), 0);
    std::sort(order.begin(), order.end(), [&](auto a, auto b) {
        return input.graph_edges[a].cost < input.graph_edges[b].cost;
    });
    for (std::size_t i = 1; i < order.size(); ++i)
        require(input.graph_edges[order[i-1]].cost != input.graph_edges[order[i]].cost,
                "oracle requires distinct weights");
    DSU components(input.num_vertices);
    std::vector<int> answer, ids;
    for (auto pos : order) {
        const auto& e = input.graph_edges[pos];
        require(e.from >= 0 && e.to >= 0 && e.from < input.num_vertices &&
                e.to < input.num_vertices && e.from != e.to, "invalid endpoints or self-loop");
        ids.push_back(e.id);
        if (components.join(e.from, e.to)) answer.push_back(e.id);
    }
    std::sort(ids.begin(), ids.end());
    require(std::adjacent_find(ids.begin(), ids.end()) == ids.end(), "duplicate input IDs");
    std::sort(answer.begin(), answer.end());
    require(std::adjacent_find(answer.begin(), answer.end()) == answer.end(), "duplicate selected IDs");
    return answer;
}
std::uint64_t fingerprint(const problem& input) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    const auto add = [&](std::uint32_t x) { hash ^= x; hash *= UINT64_C(1099511628211); };
    add(input.num_vertices); add(static_cast<std::uint32_t>(input.max_edge_id));
    add(static_cast<std::uint32_t>(static_cast<std::uint64_t>(input.max_edge_id) >> 32));
    for (const auto& e : input.graph_edges) { add(e.from); add(e.to); add(e.cost); add(e.id); }
    return hash;
}
std::uint64_t output_fingerprint(const std::vector<int>& ids) {
    std::uint64_t hash = UINT64_C(14695981039346656037);
    for (int id : ids) { hash ^= static_cast<std::uint32_t>(id); hash *= UINT64_C(1099511628211); }
    return hash;
}
void validate(const problem& input, const problem& snapshot,
              const std::vector<int>& result, const std::vector<int>& expected) {
    require(input.num_vertices == snapshot.num_vertices && input.max_edge_id == snapshot.max_edge_id &&
            input.graph_edges == snapshot.graph_edges, "solver changed complete input");
    auto sorted = result;
    std::sort(sorted.begin(), sorted.end());
    require(sorted == expected, "selected IDs differ from independent Kruskal oracle");
    require(std::adjacent_find(sorted.begin(), sorted.end()) == sorted.end(), "duplicate result IDs");
}
problem fixture(const std::string& family, int n, unsigned seed) {
    require(family == "leaf_hierarchy4" || family == "leaf_shuffled4" || family == "random_32",
            "unknown hardware-refresh family");
    const auto graph = benchmark_attachments::known(family)
        ? benchmark_attachments::make_fixture({family,n,32,0}, seed).graph
        : benchmark_fixtures::make_graph({family,n}, seed);
    std::vector<Edge> edges; edges.reserve(graph.size());
    for (const auto& e : graph) edges.emplace_back(e);
    return problem(n, std::move(edges));
}

#ifndef KKT_ENABLE_WORK_STATS
std::uint64_t clock_ns(clockid_t kind) {
    timespec ts{};
    require(clock_gettime(kind, &ts) == 0 && ts.tv_sec >= 0 && ts.tv_nsec >= 0 &&
            ts.tv_nsec < 1000000000, "clock failed");
    return std::uint64_t(ts.tv_sec) * UINT64_C(1000000000) + std::uint64_t(ts.tv_nsec);
}
std::uint64_t continuous_ns() {
    static const mach_timebase_info_data_t scale = [] {
        mach_timebase_info_data_t value{};
        require(mach_timebase_info(&value) == KERN_SUCCESS && value.numer && value.denom,
                "continuous clock failed");
        return value;
    }();
    return static_cast<std::uint64_t>(static_cast<__uint128_t>(mach_continuous_time()) * scale.numer / scale.denom);
}
struct Measurement {
    std::vector<int> result;
    std::uint64_t utc_before_ns, utc_after_ns;
    std::uint64_t continuous_before_ns, continuous_after_ns, wall_before_ns, wall_after_ns;
    std::uint64_t cpu_before_ns, cpu_after_ns;
    kkt_rusage_observer::Snapshot before{}, after{};
    bool observed, counter_valid, clock_valid;
};
template<class Function>
Measurement measure(kkt_rusage_observer::Observer& observer, bool observed,
                    bool substantive, Function&& function) {
    Measurement m{}; m.observed = observed;
    // Initialize scale before either measurement envelope, including no-ops.
    (void)continuous_ns();
    m.utc_before_ns = clock_ns(CLOCK_REALTIME);
    if (observed) m.before = kkt_rusage_observer::read(observer.pid);
    m.continuous_before_ns = continuous_ns();
    m.wall_before_ns = clock_ns(CLOCK_MONOTONIC_RAW);
    m.cpu_before_ns = clock_ns(CLOCK_PROCESS_CPUTIME_ID);
    m.result = function();
    m.cpu_after_ns = clock_ns(CLOCK_PROCESS_CPUTIME_ID);
    m.wall_after_ns = clock_ns(CLOCK_MONOTONIC_RAW);
    m.continuous_after_ns = continuous_ns();
    if (observed) m.after = kkt_rusage_observer::read(observer.pid);
    m.utc_after_ns = clock_ns(CLOCK_REALTIME);
    const bool monotone = m.cpu_after_ns >= m.cpu_before_ns && m.wall_after_ns >= m.wall_before_ns &&
                          m.continuous_after_ns >= m.continuous_before_ns;
    const auto wall = m.wall_after_ns - m.wall_before_ns;
    const auto continuous = m.continuous_after_ns - m.continuous_before_ns;
    const auto gap = wall > continuous ? wall - continuous : continuous - wall;
    m.clock_valid = monotone && gap < UINT64_C(10000000) + wall/100 &&
        (!substantive || (m.cpu_after_ns > m.cpu_before_ns && wall > 0));
    m.counter_valid = !observed || (observer.pid > 1 && observer.timebase_result == KERN_SUCCESS &&
        observer.timebase.numer && observer.timebase.denom &&
        kkt_rusage_observer::pair_valid(m.before, m.after) &&
        (!observer.have_previous || kkt_rusage_observer::pair_valid(observer.previous, m.before)) &&
        m.before.after_ns <= m.wall_before_ns && m.wall_after_ns <= m.after.before_ns &&
        (!substantive || (m.after.value[2] > m.before.value[2] && m.after.value[3] > m.before.value[3])));
    if (observed) { observer.previous = m.after; observer.have_previous = true; }
    return m;
}
void print_interval(const Measurement& m, const kkt_rusage_observer::Observer& observer) {
    std::cout << ",\"pid\":" << observer.pid
              << ",\"utc_before_ns\":" << m.utc_before_ns << ",\"utc_after_ns\":" << m.utc_after_ns
              << ",\"cpu_before_ns\":" << m.cpu_before_ns << ",\"cpu_after_ns\":" << m.cpu_after_ns
              << ",\"wall_before_ns\":" << m.wall_before_ns << ",\"wall_after_ns\":" << m.wall_after_ns
              << ",\"continuous_before_ns\":" << m.continuous_before_ns << ",\"continuous_after_ns\":" << m.continuous_after_ns
              << ",\"cpu_ns\":" << m.cpu_after_ns-m.cpu_before_ns
              << ",\"wall_ns\":" << m.wall_after_ns-m.wall_before_ns
              << ",\"continuous_ns\":" << m.continuous_after_ns-m.continuous_before_ns
              << ",\"clock_guard\":\"" << (m.clock_valid?"pass":"failed") << "\",\"observation\":";
    if (m.observed) observer.print_pair(std::cout, m.before, m.after, m.counter_valid);
    else std::cout << "null";
}
void require_measurement(const Measurement& m) {
    require(m.clock_valid, "continuous/raw clock guard failed; retained failing record");
    require(m.counter_valid, "V6 unavailable, nonmonotone, invalid identity/subset, or zero substantive I/C; retained failing record");
}
void noop(kkt_rusage_observer::Observer& observer, const std::string& position, int index) {
    const auto m = measure(observer, true, false, [] { return std::vector<int>{}; });
    std::cout << "{\"type\":\"noop\",\"position\":\"" << position << "\",\"index\":" << index
              << ",\"mode\":\"observed\"";
    print_interval(m, observer); std::cout << "}\n" << std::flush;
    require_measurement(m);
}
__attribute__((noinline)) std::uint64_t probe_loop(std::uint64_t seed, std::uint64_t count) {
    auto x = seed;
    for (std::uint64_t i = 0; i < count; ++i) {
        x ^= x >> 12; x ^= x << 25; x ^= x >> 27;
        x *= UINT64_C(2685821657736338717);
    }
    return x;
}
void probe() {
    kkt_rusage_observer::Observer observer;
    const auto seed = UINT64_C(0x9e3779b97f4a7c15) ^ static_cast<std::uint64_t>(getpid());
    std::cout << "{\"type\":\"capability\",\"pid\":" << observer.pid << ",\"seed\":" << seed << "}\n";
    for (int i = 0; i < 32; ++i) noop(observer,"capability",i);
    for (int i = 0; i < 6; ++i) {
        const std::uint64_t iterations = UINT64_C(1000000)*(1+i%2);
        const auto expected = probe_loop(seed, iterations);
        const auto m = measure(observer, true, true, [&] {
            // The volatile runtime seed prevents reuse of the reference call.
            volatile std::uint64_t runtime_seed = seed;
            const auto value = probe_loop(runtime_seed, iterations);
            return std::vector<int>{static_cast<int>(value>>32), static_cast<int>(value)};
        });
        const auto value = (std::uint64_t(static_cast<std::uint32_t>(m.result[0]))<<32) |
                          static_cast<std::uint32_t>(m.result[1]);
        std::cout << "{\"type\":\"probe_loop\",\"index\":" << i << ",\"iterations\":" << iterations
                  << ",\"checksum\":" << value << ",\"expected_checksum\":" << expected;
        print_interval(m, observer); std::cout << "}\n" << std::flush;
        require_measurement(m); require(value == expected, "probe checksum failed");
    }
    std::cout << "{\"type\":\"complete\",\"status\":\"pass\",\"noops\":32,\"loops\":6}\n";
}
#endif

void self_test() {
    std::vector<problem> cases;
    cases.emplace_back(0, std::vector<Edge>{});
    cases.emplace_back(7, std::vector<Edge>{});
    cases.emplace_back(9, std::vector<Edge>{{0,1,INT32_MIN,INT32_MAX}, {1,2,-7,INT32_MIN},
        {0,2,0,-1}, {3,4,7,0}, {4,5,INT32_MAX,131071}, {3,5,9,-999}});
    for (const char* family : {"leaf_hierarchy4","leaf_shuffled4","random_32"})
        for (unsigned seed : {19000013U,19000043U}) cases.push_back(fixture(family,1024,seed));
    std::mt19937 rng(20261109);
    for (int trial = 0; trial < 40; ++trial) {
        const int n = 3+trial, m = 4*n;
        std::vector<int> costs(m); std::iota(costs.begin(), costs.end(), -m/2);
        std::shuffle(costs.begin(), costs.end(), rng);
        std::vector<Edge> edges;
        for (int i = 0; i < m; ++i) {
            const int a = int(rng()%n); int b = int(rng()%(n-1)); if (b >= a) ++b;
            edges.emplace_back(a,b,costs[i],i==0?INT32_MAX:INT32_MIN+i);
        }
        cases.emplace_back(n+trial%4,std::move(edges),INT64_MAX);
    }
    int solves = 0;
    for (const auto& input : cases) {
        const auto snapshot = input;
        const auto expected = mst_ids(input);
        for (unsigned seed : {1U,42U,19000043U}) {
            const auto result = kkt_edge_ids(input, seed);
            validate(input,snapshot,result,expected);
            require(kkt_edge_ids(input,seed) == result, "seed replay changed ordered output");
            validate(input,snapshot,result,expected); solves += 2;
        }
    }
    std::cout << "{\"type\":\"self_test\",\"status\":\"pass\",\"fixtures\":" << cases.size()
              << ",\"solves\":" << solves << "}\n";
}

void run(const std::string& family, int n, unsigned graph_seed, unsigned solver_seed, bool reverse) {
    const auto input = fixture(family,n,graph_seed);
    const auto snapshot = input; // Complete field-for-field nonmutation oracle.
    const auto expected = mst_ids(input);
    const auto fp = fingerprint(input);
    const auto ordered = kkt_edge_ids(input,solver_seed);
    validate(input,snapshot,ordered,expected);
    const auto output_fp = output_fingerprint(ordered);
    std::cout << "{\"type\":\"case\",\"pid\":" << getpid() << ",\"family\":\"" << family << "\",\"n\":" << n
              << ",\"m\":" << input.graph_edges.size() << ",\"N\":" << std::uint64_t(n)+input.graph_edges.size()
              << ",\"graph_seed\":" << graph_seed << ",\"solver_seed\":" << solver_seed
              << ",\"reverse\":" << (reverse?"true":"false") << ",\"result_contract\":\"vector\""
              << ",\"fingerprint\":" << fp << ",\"output_fingerprint\":" << output_fp
              << ",\"selected\":" << ordered.size() << "}\n" << std::flush;
#ifdef KKT_ENABLE_WORK_STATS
    kkt_work::WorkStats stats;
    std::vector<int> result;
    { kkt_work::ScopedWorkStats scope(stats); result = kkt_edge_ids(input,solver_seed); }
    validate(input,snapshot,result,expected);
    require(result == ordered, "work call changed exact ordered result");
    std::cout << "{\"type\":\"work\",\"oracle\":\"pass\",\"input_unchanged\":true,\"output_fingerprint\":"
              << output_fingerprint(result) << ",\"work_proxy\":" << benchmark_work::total_work_proxy(stats)
              << ",\"fields\":{";
    bool first = true;
    for (const auto& field : benchmark_work::fields) {
        if (!first) std::cout << ','; first = false;
        std::cout << '"' << field.name << "\":" << stats.*(field.member);
    }
    std::cout << "}}\n{\"type\":\"complete\",\"status\":\"pass\",\"calls\":1,\"noops\":0}\n";
#else
    kkt_rusage_observer::Observer observer;
    noop(observer,"before",0);
    int calls = 0;
    for (int round = -1; round < 6; ++round) {
        std::array<bool,2> order{true,false};
        if ((round >= 0 && round%2) != reverse) std::reverse(order.begin(),order.end());
        for (bool observed : order) {
            double load[3]{}; const int load_count = getloadavg(load,3);
            const auto m = measure(observer,observed,true,[&] { return kkt_edge_ids(input,solver_seed); });
            // Retain the failing counter/clock pair before stopping. Oracle
            // validation and returned-vector destruction are outside clocks.
            std::cout << "{\"type\":\"call\",\"call\":" << calls++ << ",\"round\":" << round
                      << ",\"warmup\":" << (round<0?"true":"false") << ",\"mode\":\""
                      << (observed?"observed":"plain") << "\",\"load1\":" << (load_count>=1?load[0]:-1);
            print_interval(m,observer);
            const bool result_ok = m.result == ordered;
            const bool unchanged = input.num_vertices == snapshot.num_vertices && input.max_edge_id == snapshot.max_edge_id &&
                                   input.graph_edges == snapshot.graph_edges;
            std::cout << ",\"oracle\":\"" << (result_ok?"pass":"failed") << "\",\"input_unchanged\":"
                      << (unchanged?"true":"false") << ",\"selected\":" << m.result.size()
                      << ",\"output_fingerprint\":" << output_fingerprint(m.result) << "}\n" << std::flush;
            require_measurement(m);
            require(result_ok && unchanged, "timed ordered-result/full-input oracle failed");
        }
    }
    noop(observer,"after",1);
    std::cout << "{\"type\":\"complete\",\"status\":\"pass\",\"calls\":" << calls << ",\"noops\":2}\n";
#endif
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 2 && std::string(argv[1]) == "--self-test") self_test();
#ifndef KKT_ENABLE_WORK_STATS
        else if (argc == 2 && std::string(argv[1]) == "--probe") probe();
#endif
        else if (argc == 6 && (std::string(argv[5]) == "forward" || std::string(argv[5]) == "reverse"))
            run(argv[1],std::stoi(argv[2]),std::stoul(argv[3]),std::stoul(argv[4]),std::string(argv[5]) == "reverse");
        else throw std::runtime_error("usage: binary --self-test|--probe OR FAMILY N GRAPH_SEED SOLVER_SEED forward|reverse");
        return 0;
    } catch (const std::exception& error) { std::cerr << error.what() << '\n'; return 1; }
}
