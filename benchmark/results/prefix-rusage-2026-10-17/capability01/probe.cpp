// Public self-process capability check only. No benchmark or child process.
#include <libproc.h>
#include <mach/mach_time.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <cerrno>
#include <cinttypes>
#include <cstdint>
#include <cstdio>
#include <cstring>

#if !defined(__APPLE__) || !defined(__aarch64__) || !defined(RUSAGE_INFO_V6)
#error "This capability probe requires the native arm64 macOS V6 public SDK"
#endif

namespace {
constexpr std::size_t empty_pairs = 32, work_pairs = 6;
constexpr std::size_t pairs_per_flavor = empty_pairs + work_pairs;
volatile std::uint64_t seed = 0;
volatile std::uint64_t sink = 0;

// The volatile seed is read once per call; only the final checksum is stored.
// The loop itself uses ordinary unsigned arithmetic and has no volatile loads.
__attribute__((noinline)) std::uint64_t work(std::uint64_t count) {
    std::uint64_t x = seed;
    for (std::uint64_t i = 0; i < count; ++i) {
        x ^= x >> 12;
        x ^= x << 25;
        x ^= x >> 27;
        x *= UINT64_C(2685821657736338717);
    }
    sink = x;
    return x;
}

struct Snapshot {
    int result = -1, error = 0;
    bool clock_ok = true;
    std::uint64_t before_ns = 0, after_ns = 0, start = 0, exit = 0;
    std::array<unsigned char, 16> uuid{};
    // Mach ticks for times; retired instructions and CPU cycles for counts.
    std::array<std::uint64_t, 8> value{};
};
struct Pair {
    int flavor = 0;
    std::uint64_t iterations = 0, checksum = 0;
    Snapshot before{}, after{};
};
std::uint64_t now(bool& ok) {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t) != 0 || t.tv_sec < 0 ||
        t.tv_nsec < 0 || t.tv_nsec >= 1000000000) {
        ok = false;
        return 0;
    }
    return std::uint64_t(t.tv_sec) * UINT64_C(1000000000) + std::uint64_t(t.tv_nsec);
}
template<class T> Snapshot read(int flavor, int pid) {
    T raw{};
    Snapshot s;
    s.before_ns = now(s.clock_ok);
    errno = 0;
    s.result = proc_pid_rusage(pid, flavor, reinterpret_cast<rusage_info_t*>(&raw));
    s.error = errno;
    s.after_ns = now(s.clock_ok);
    if (s.result == 0) {
        s.start = raw.ri_proc_start_abstime;
        s.exit = raw.ri_proc_exit_abstime;
        std::memcpy(s.uuid.data(), raw.ri_uuid, s.uuid.size());
        s.value = {raw.ri_user_time, raw.ri_system_time, raw.ri_instructions,
                   raw.ri_cycles, 0, 0, 0, 0};
        if constexpr (sizeof(T) == sizeof(rusage_info_v6)) {
            s.value[4] = raw.ri_user_ptime;
            s.value[5] = raw.ri_system_ptime;
            s.value[6] = raw.ri_pinstructions;
            s.value[7] = raw.ri_pcycles;
        }
    }
    return s;
}
bool valid(const Snapshot& s, bool v6) {
    if (s.result != 0 || s.error != 0 || !s.clock_ok || s.start == 0 ||
        s.exit != 0 || s.after_ns < s.before_ns) return false;
    for (std::size_t i = 0; v6 && i < 4; ++i)
        if (s.value[i + 4] > s.value[i]) return false;
    return true;
}
bool monotone(const Snapshot& a, const Snapshot& b, bool v6) {
    if (!valid(a, v6) || !valid(b, v6) || a.start != b.start || a.uuid != b.uuid ||
        b.before_ns < a.after_ns) return false;
    for (std::size_t i = 0; i < (v6 ? 8U : 4U); ++i)
        if (b.value[i] < a.value[i]) return false;
    for (std::size_t i = 0; v6 && i < 4; ++i)
        if (b.value[i + 4] - a.value[i + 4] > b.value[i] - a.value[i]) return false;
    return true;
}
constexpr const char* fields[] = {"user_time_mach", "system_time_mach", "instructions",
    "cycles", "user_ptime_mach", "system_ptime_mach", "pinstructions", "pcycles"};
const char* boolean(bool v) { return v ? "true" : "false"; }
void print(const Snapshot& s) {
    std::printf("{\"result\":%d,\"errno\":%d,\"clock_ok\":%s,\"before_ns\":%" PRIu64
                ",\"after_ns\":%" PRIu64 ",\"proc_start_abstime\":%" PRIu64
                ",\"proc_exit_abstime\":%" PRIu64 ",\"uuid_hex\":\"",
                s.result, s.error, boolean(s.clock_ok), s.before_ns, s.after_ns, s.start, s.exit);
    for (auto c : s.uuid) std::printf("%02x", static_cast<unsigned>(c));
    std::printf("\"");
    for (std::size_t i = 0; i < 8; ++i) std::printf(",\"%s\":%" PRIu64, fields[i], s.value[i]);
    std::printf("}");
}
} // namespace

int main() {
    const int pid = getpid();
    seed = UINT64_C(0x9e3779b97f4a7c15) ^ static_cast<std::uint64_t>(pid);
    mach_timebase_info_data_t timebase{};
    const auto timebase_result = mach_timebase_info(&timebase);
    std::array<Pair, 2 * pairs_per_flavor> rows{};
    // All allocation and output are outside these brackets. V4 and V6 are
    // independent attempts, not a silent fallback. No yield/sleep is inserted.
    for (std::size_t f = 0; f < 2; ++f) {
        for (std::size_t i = 0; i < pairs_per_flavor; ++i) {
            auto& p = rows[f * pairs_per_flavor + i];
            p.flavor = f == 0 ? RUSAGE_INFO_V4 : RUSAGE_INFO_V6;
            p.iterations = i < empty_pairs ? 0 : ((i - empty_pairs) % 2 + 1) * 1000000;
            p.before = f == 0 ? read<rusage_info_v4>(p.flavor, pid) : read<rusage_info_v6>(p.flavor, pid);
            if (p.iterations != 0) p.checksum = work(p.iterations);
            p.after = f == 0 ? read<rusage_info_v4>(p.flavor, pid) : read<rusage_info_v6>(p.flavor, pid);
        }
    }
    std::array<bool, 2> ok{true, true}, positive{true, true}, growth{false, false}, p_observed{false, false};
    std::array<std::uint64_t, 2> expected_checksum{};
    bool checksums_ok = true;
    for (std::size_t f = 0; f < 2; ++f) {
        std::array<std::uint64_t, 3> one{}, two{};
        for (std::size_t i = 0; i < pairs_per_flavor; ++i) {
            const auto& p = rows[f * pairs_per_flavor + i];
            const bool pair_ok = monotone(p.before, p.after, f == 1);
            ok[f] = ok[f] && pair_ok;
            if (i) ok[f] = ok[f] && monotone(rows[f * pairs_per_flavor + i - 1].after, p.before, f == 1);
            if (p.iterations) {
                const std::size_t j = (i - empty_pairs) % 2;
                if (f == 0 && i < empty_pairs + 2) expected_checksum[j] = p.checksum;
                checksums_ok = checksums_ok && p.checksum == expected_checksum[j];
                const bool nonzero = pair_ok && p.after.value[2] > p.before.value[2] &&
                    p.after.value[3] > p.before.value[3] && p.after.value[0] > p.before.value[0];
                positive[f] = positive[f] && nonzero;
                if (pair_ok) (j ? two : one)[(i - empty_pairs) / 2] = p.after.value[2] - p.before.value[2];
            }
            p_observed[f] = p_observed[f] || (pair_ok && p.after.value[6] > p.before.value[6]);
        }
        std::sort(one.begin(), one.end()); std::sort(two.begin(), two.end());
        growth[f] = positive[f] && two[1] > one[1];
    }
    const bool pass = timebase_result == KERN_SUCCESS && timebase.numer && timebase.denom &&
        ok[0] && ok[1] && positive[0] && positive[1] && growth[0] && growth[1] && checksums_ok;
    std::printf("{\"schema\":\"kkt_rusage_capability_v1\",\"pid\":%d,\"seed\":%" PRIu64
                ",\"timebase_result\":%d,\"timebase_numer\":%u,\"timebase_denom\":%u,"
                "\"v4_bytes\":%zu,\"v6_bytes\":%zu,\"empty_pairs_per_flavor\":32,"
                "\"work_pairs_per_flavor\":6,\"v4_p_fields_unavailable\":true,\"flavors\":[",
                pid, static_cast<std::uint64_t>(seed), timebase_result, timebase.numer, timebase.denom,
                sizeof(rusage_info_v4), sizeof(rusage_info_v6));
    for (std::size_t f = 0; f < 2; ++f) {
        std::printf("%s{\"flavor\":%d,\"identity_monotonic_subset_ok\":%s,\"all_work_deltas_positive\":%s,"
                    "\"median_2m_instructions_gt_1m\":%s,\"positive_p_instructions_observed\":%s}",
                    f ? "," : "", f ? 6 : 4, boolean(ok[f]), boolean(positive[f]), boolean(growth[f]), boolean(p_observed[f]));
    }
    std::printf("],\"checksums_consistent\":%s,\"capability_checks_pass\":%s,\"rows\":[", boolean(checksums_ok), boolean(pass));
    for (std::size_t i = 0; i < rows.size(); ++i) {
        const auto& p = rows[i];
        std::printf("%s{\"index\":%zu,\"flavor\":%d,\"iterations\":%" PRIu64 ",\"checksum\":%" PRIu64 ",\"before\":",
                    i ? "," : "", i, p.flavor, p.iterations, p.checksum);
        print(p.before); std::printf(",\"after\":"); print(p.after); std::printf("}");
    }
    std::printf("]}\n");
    if (std::fflush(stdout) != 0) return 3;
    return pass ? 0 : 2;
}
