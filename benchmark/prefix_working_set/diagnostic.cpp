#include "query_loop.hpp"
#include "verifier/experimental_prefix_label_depth.hpp"
#include <algorithm>
#include <chrono>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <sys/sysctl.h>
#include <time.h>
#include <unistd.h>
#include <vector>
#if defined(NDEBUG) || defined(KKT_ENABLE_WORK_STATS) || defined(KKT_ENABLE_PHASE_STATS)
#error "This diagnostic requires assertions and no work/phase instrumentation"
#endif
namespace {
void require(bool yes, const char* why) { if (!yes) throw std::runtime_error(why); }
unsigned number(const char* text) {
    const std::string s(text); std::size_t used = 0;
    require(!s.empty() && s.find_first_not_of("0123456789") == std::string::npos, "invalid integer");
    const auto value = std::stoull(s, &used);
    require(used == s.size() && value <= std::numeric_limits<unsigned>::max(), "integer overflow");
    return static_cast<unsigned>(value);
}
std::uint64_t ns(clockid_t clock) {
    timespec t{}; require(clock_gettime(clock, &t) == 0, "clock failure");
    return static_cast<std::uint64_t>(t.tv_sec) * UINT64_C(1000000000) + t.tv_nsec;
}
// SplitMix64, modulo-2^64 arithmetic; restart from the same seed for every
// condition, consuming exactly two words per pair, then mask outside timing.
std::uint64_t next(std::uint64_t& state) {
    std::uint64_t z = (state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}
void hash_int(std::uint64_t& h, unsigned value) {
    for (unsigned shift = 0; shift < 32; shift += 8) {
        h ^= (value >> shift) & 255u; h *= UINT64_C(1099511628211);
    }
}
bool power_two(std::uint64_t x) { return x && !(x & (x-1)); }
struct Coverage {
    std::uint64_t unique = 0, lines = 0, pages = 0;
    std::uint64_t digest = UINT64_C(14695981039346656037);
};
Coverage prepare(std::vector<QueryPair>& pairs,
                 std::vector<unsigned char>& seen,
                 const verifier_detail::prefix_label_depth_lca& lca,
                 unsigned height, unsigned width_bits, unsigned seed,
                 unsigned line_bytes, unsigned page_bytes) {
    const unsigned leaves = 1u << height, first = leaves-1, width = 1u << width_bits;
    require(seen.size()>=2*width, "coverage scratch bound");
    std::fill(seen.begin(),seen.begin()+2*width,0); // fixed allocation, outside timer
    std::uint64_t state = seed;
    Coverage result;
    for (auto& pair : pairs) {
        const unsigned left = static_cast<unsigned>(next(state) & (width-1));
        const unsigned right = static_cast<unsigned>(next(state) & (width-1));
        pair = {static_cast<int>(first+left), static_cast<int>(first+leaves/4+right)};
        seen[left] = 1; seen[width+right] = 1;
        hash_int(result.digest, static_cast<unsigned>(pair.left));
        hash_int(result.digest, static_cast<unsigned>(pair.right));
        const auto& a = lca.label_words(pair.left);
        const auto& b = lca.label_words(pair.right);
        const std::uint64_t difference = a.code ^ b.code;
        require(difference != 0 && (difference >> 61) == 1, "quarter XOR invariant");
        require((a.boundaries & b.boundaries & (UINT64_MAX << 62)) == (UINT64_C(1) << 62),
                "quarter boundary invariant");
        require(lca.query_depth(pair.left, pair.right) == 1, "untimed per-query oracle");
    }
    std::uintptr_t last_line = UINTPTR_MAX, last_page = UINTPTR_MAX;
    for (unsigned window = 0; window < 2; ++window) {
        for (unsigned offset = 0; offset < width; ++offset) {
            if (!seen[window*width+offset]) continue;
            ++result.unique;
            const auto& label = lca.label_words(static_cast<int>(first+window*(leaves/4)+offset));
            // Count all bytes of BOTH actual uint64 fields, with actual base
            // alignment. A record straddling a granule contributes both units.
            const auto begin = reinterpret_cast<std::uintptr_t>(&label);
            const auto end = begin+sizeof(label)-1;
            for (auto unit = begin/line_bytes; unit <= end/line_bytes; ++unit)
                if (unit != last_line) { ++result.lines; last_line = unit; }
            for (auto unit = begin/page_bytes; unit <= end/page_bytes; ++unit)
                if (unit != last_page) { ++result.pages; last_page = unit; }
        }
    }
    return result;
}
}
int main(int argc, char** argv) {
    try {
        require(argc == 9, "usage: diagnostic HEIGHT Q_BITS MIN_WIDTH_BITS MAX_WIDTH_BITS SEED ORDER ROTATION REPS");
        const unsigned height=number(argv[1]), qbits=number(argv[2]), low=number(argv[3]), high=number(argv[4]);
        const unsigned seed=number(argv[5]), rotation=number(argv[7]), reps=number(argv[8]);
        const std::string order(argv[6]);
        require(height>=2 && height<=22 && qbits>=8 && qbits<=20 && low<=high && high<=height-2
                && seed>0 && rotation<=3 && reps>=1 && reps<=3 && (order=="ascending" || order=="descending"),
                "arguments outside declared bounds");
        // Darwin may expose this sysctl as a 32- or 64-bit scalar. The runner
        // requires little-endian arm64; zero initialization handles either.
        std::uint64_t native_line=0; std::size_t line_size=sizeof(native_line);
        require(sysctlbyname("hw.cachelinesize", &native_line, &line_size, nullptr, 0)==0
                && (line_size==4 || line_size==8) && native_line<=std::numeric_limits<unsigned>::max()
                && power_two(native_line) && native_line>=8, "native cache-line query");
        const unsigned line_bytes=static_cast<unsigned>(native_line);
        const long pages=sysconf(_SC_PAGESIZE);
        require(pages>0 && pages<=std::numeric_limits<unsigned>::max() && power_two(pages), "native page query");
        const unsigned page_bytes=static_cast<unsigned>(pages);
        const unsigned leaves=1u<<height, n=2*leaves-1, q=1u<<qbits;
        const auto setup_start=ns(CLOCK_MONOTONIC);
        std::vector<std::vector<int>> graph(n);
        for (unsigned v=0; v<leaves-1; ++v) graph[v]={static_cast<int>(2*v+1),static_cast<int>(2*v+2)};
        const auto constructor_start=ns(CLOCK_MONOTONIC);
        const verifier_detail::prefix_label_depth_lca lca(static_cast<int>(n),graph,0);
        const auto constructor_ns=ns(CLOCK_MONOTONIC)-constructor_start;
        require(lca.word_eligible() && lca.maximum_label_bits()==2*height-1, "word eligibility/length invariant");
        std::vector<QueryPair> pairs(q);
        std::vector<unsigned char> seen(2u<<high,0); // fixed maximum-width scratch
        const auto setup_ns=ns(CLOCK_MONOTONIC)-setup_start;
        const auto label_base=reinterpret_cast<std::uintptr_t>(&lca.label_words(0));
        const auto pair_base=reinterpret_cast<std::uintptr_t>(pairs.data());
        const auto coverage_base=reinterpret_cast<std::uintptr_t>(seen.data());
        for (unsigned position=0; position<=high-low; ++position) {
            const unsigned target_bits=order=="ascending" ? low+position : high-position;
            for (unsigned condition_position=0; condition_position<2; ++condition_position) {
                const bool target=(condition_position==((position+rotation)&1u));
                const unsigned width_bits=target ? target_bits : low;
                const auto coverage=prepare(pairs,seen,lca,height,width_bits,seed,line_bytes,page_bytes);
                for (unsigned rep=0; rep<=reps; ++rep) {
                    const auto utc_start=ns(CLOCK_REALTIME), cpu_start=ns(CLOCK_PROCESS_CPUTIME_ID);
                    const auto wall_start=ns(CLOCK_MONOTONIC);
                    const auto sum=query_loop(lca,pairs.data(),pairs.size());
                    const auto wall=ns(CLOCK_MONOTONIC)-wall_start;
                    const auto cpu=ns(CLOCK_PROCESS_CPUTIME_ID)-cpu_start, utc_end=ns(CLOCK_REALTIME);
                    if (!(sum==q && wall>0 && cpu>0))
                        throw std::runtime_error("timed checksum/clock invariant: checksum="+std::to_string(sum)
                            +" expected="+std::to_string(q)+" wall_ns="+std::to_string(wall)
                            +" cpu_ns="+std::to_string(cpu));
                    std::cout<<"{\"schema\":\"kkt_prefix_working_set_row_v1\",\"height\":"<<height
                      <<",\"n\":"<<n<<",\"q\":"<<q<<",\"seed\":"<<seed<<",\"order\":\""<<order
                      <<"\",\"rotation\":"<<rotation<<",\"position\":"<<position<<",\"target_bits\":"<<target_bits
                      <<",\"condition_position\":"<<condition_position<<",\"condition\":\""<<(target?"target":"anchor")
                      <<"\",\"width_bits\":"<<width_bits<<",\"repetition\":"<<rep<<",\"warmup\":"<<(rep==0?"true":"false")
                      <<",\"checksum\":"<<sum<<",\"wall_ns\":"<<wall<<",\"cpu_ns\":"<<cpu
                      <<",\"utc_start_ns\":"<<utc_start<<",\"utc_end_ns\":"<<utc_end
                      <<",\"stream_digest\":"<<coverage.digest<<",\"unique_endpoints\":"<<coverage.unique
                      <<",\"touched_label_bytes\":"<<16*coverage.unique<<",\"addressable_label_bytes\":"<<(UINT64_C(32)<<width_bits)
                      <<",\"cacheline_bytes\":"<<line_bytes<<",\"page_bytes\":"<<page_bytes
                      <<",\"touched_cachelines\":"<<coverage.lines<<",\"touched_pages\":"<<coverage.pages
                      <<",\"label_base_address\":"<<label_base<<",\"pair_buffer_address\":"<<pair_base
                      <<",\"full_label_bytes\":"<<UINT64_C(16)*n<<",\"pair_buffer_bytes\":"<<UINT64_C(8)*q
                      <<",\"coverage_buffer_bytes\":"<<seen.size()
                      <<",\"coverage_buffer_address\":"<<coverage_base
                      <<",\"maximum_label_bits\":"<<lca.maximum_label_bits()<<",\"constructor_ns\":"<<constructor_ns
                      <<",\"setup_ns\":"<<setup_ns<<",\"validation\":\"pass\"}\n"<<std::flush;
                }
            }
        }
        return 0;
    } catch (const std::exception& error) {
        std::cerr<<"working_set: "<<error.what()<<'\n'; return 1;
    }
}
