#pragma once
// Main-only observer. The solver and its eight production objects are unchanged.
#include <libproc.h>
#include <mach/mach_time.h>
#include <sys/resource.h>
#include <time.h>
#include <unistd.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <ostream>

#if !defined(__APPLE__) || !defined(__aarch64__) || !defined(RUSAGE_INFO_V6)
#error "rusage diagnostic requires native arm64 macOS and public V6 SDK"
#endif
#if defined(NDEBUG) || defined(KKT_ENABLE_WORK_STATS) || defined(KKT_ENABLE_PHASE_STATS) || defined(KKT_SCALING_ALLOCATIONS)
#error "rusage diagnostic requires the unchanged assertion-enabled plain profile"
#endif

namespace kkt_rusage_observer {
struct Snapshot {
    int result = -1, error = 0;
    bool clock_ok = true;
    std::uint64_t before_ns = 0, after_ns = 0, start = 0, exit = 0;
    std::array<unsigned char, 16> uuid{};
    // Times remain raw Mach ticks. Counts remain raw retired instructions/cycles.
    std::array<std::uint64_t, 8> value{};
};
constexpr const char* fields[] = {"user_time_mach", "system_time_mach", "instructions", "cycles",
    "user_ptime_mach", "system_ptime_mach", "pinstructions", "pcycles"};
inline std::uint64_t now(bool& ok) {
    timespec t{};
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t) != 0 || t.tv_sec < 0 ||
        t.tv_nsec < 0 || t.tv_nsec >= 1000000000) { ok = false; return 0; }
    return std::uint64_t(t.tv_sec) * UINT64_C(1000000000) + std::uint64_t(t.tv_nsec);
}
inline Snapshot read(int pid) {
    rusage_info_v6 raw{};
    Snapshot s;
    s.before_ns = now(s.clock_ok);
    errno = 0;
    s.result = proc_pid_rusage(pid, RUSAGE_INFO_V6, reinterpret_cast<rusage_info_t*>(&raw));
    s.error = errno;
    s.after_ns = now(s.clock_ok);
    if (s.result == 0) {
        s.start = raw.ri_proc_start_abstime; s.exit = raw.ri_proc_exit_abstime;
        std::memcpy(s.uuid.data(), raw.ri_uuid, s.uuid.size());
        s.value = {raw.ri_user_time, raw.ri_system_time, raw.ri_instructions, raw.ri_cycles,
                   raw.ri_user_ptime, raw.ri_system_ptime, raw.ri_pinstructions, raw.ri_pcycles};
    }
    return s;
}
inline bool valid(const Snapshot& s) {
    if (s.result != 0 || s.error != 0 || !s.clock_ok || s.start == 0 || s.exit != 0 ||
        s.after_ns < s.before_ns) return false;
    for (std::size_t i = 0; i < 4; ++i) if (s.value[i + 4] > s.value[i]) return false;
    return true;
}
inline bool pair_valid(const Snapshot& a, const Snapshot& b) {
    if (!valid(a) || !valid(b) || a.start != b.start || a.uuid != b.uuid ||
        b.before_ns < a.after_ns) return false;
    for (std::size_t i = 0; i < 8; ++i) if (b.value[i] < a.value[i]) return false;
    for (std::size_t i = 0; i < 4; ++i)
        if (b.value[i + 4] - a.value[i + 4] > b.value[i] - a.value[i]) return false;
    return true;
}
inline void print(std::ostream& out, const Snapshot& s) {
    out << "{\"result\":" << s.result << ",\"errno\":" << s.error
        << ",\"clock_ok\":" << (s.clock_ok ? "true" : "false")
        << ",\"before_ns\":" << s.before_ns << ",\"after_ns\":" << s.after_ns
        << ",\"proc_start_abstime\":" << s.start << ",\"proc_exit_abstime\":" << s.exit
        << ",\"uuid_hex\":\"";
    constexpr char hex[] = "0123456789abcdef";
    for (auto c : s.uuid) out << hex[c >> 4] << hex[c & 15];
    out << '"';
    for (std::size_t i = 0; i < 8; ++i) out << ",\"" << fields[i] << "\":" << s.value[i];
    out << '}';
}
struct Observer {
    const int pid = getpid();
    mach_timebase_info_data_t timebase{};
    const kern_return_t timebase_result = mach_timebase_info(&timebase);
    Snapshot previous{};
    bool have_previous = false;
    bool valid_pair(const Snapshot& a, const Snapshot& b) const {
        return pid > 1 && timebase_result == KERN_SUCCESS && timebase.numer && timebase.denom &&
            pair_valid(a, b) && (!have_previous || pair_valid(previous, a)) &&
            b.value[2] > a.value[2] && b.value[3] > a.value[3];
    }
    void print_pair(std::ostream& out, const Snapshot& a, const Snapshot& b, bool okay) const {
        out << "{\"schema\":\"kkt_prefix_rusage_observation_v1\",\"flavor\":6,\"pid\":" << pid
            << ",\"timebase_result\":" << timebase_result << ",\"timebase_numer\":" << timebase.numer
            << ",\"timebase_denom\":" << timebase.denom << ",\"before\":";
        print(out, a); out << ",\"after\":"; print(out, b);
        out << ",\"validation\":\"" << (okay ? "pass" : "failed") << "\"}";
    }
};
} // namespace kkt_rusage_observer
