#ifndef KKT_LCA_BRANCH_DIAGNOSTIC_HPP
#define KKT_LCA_BRANCH_DIAGNOSTIC_HPP

// Dedicated untimed diagnostic only. This header does not touch WorkStats.
#include <array>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <stdexcept>

namespace kkt_lca_diagnostic {
enum class Branch : unsigned { same = 0, adjacent = 1, middle = 2 };
struct Bucket {
    std::uint64_t builds = 0, vertices = 0, euler_entries = 0, sparse_cells = 0;
    std::array<std::uint64_t, 3> queries{};
    std::array<std::uint64_t, 3> query_weighted_vertices{};
    std::array<std::uint64_t, 3> query_weighted_euler_entries{};
    std::array<std::uint64_t, 3> query_weighted_sparse_cells{};
    std::array<std::uint64_t, 32> middle_levels{};
};
struct Stats { std::array<Bucket, 32> by_vertex_log2{}; };
inline thread_local Stats* active = nullptr;

inline void require(bool condition, const char* message) {
    if (!condition) throw std::logic_error(message);
}
inline unsigned log2_positive(std::uint64_t x) {
    require(x > 0, "LCA diagnostic log domain");
    unsigned level = 0;
    while (x >>= 1) ++level;
    return level;
}
inline void add(std::uint64_t& destination, std::uint64_t amount) {
    require(amount <= std::numeric_limits<std::uint64_t>::max()-destination,
            "LCA diagnostic counter overflow");
    destination += amount;
}
inline std::uint64_t sparse_cells(int blocks) {
    require(blocks > 0, "LCA diagnostic block domain");
    // A positive int has at most 31 value bits on the intended host; the
    // product still fits uint64_t. Keep the check independent of that host.
    const auto count = static_cast<std::uint64_t>(blocks);
    const auto levels = static_cast<std::uint64_t>(log2_positive(count))+1;
    require(count <= std::numeric_limits<std::uint64_t>::max()/levels,
            "LCA diagnostic sparse-cell overflow");
    return count*levels;
}
inline Bucket& bucket(int vertices) {
    require(active && vertices > 0, "LCA diagnostic context/domain");
    const unsigned index = log2_positive(static_cast<std::uint64_t>(vertices));
    require(index < active->by_vertex_log2.size(), "LCA diagnostic size domain");
    return active->by_vertex_log2[index];
}
inline void construction(int vertices, std::size_t euler, int blocks) {
    require(active != nullptr, "LCA diagnostic missing recorder");
    require(euler > 0, "LCA diagnostic Euler domain");
    auto& b = bucket(vertices);
    add(b.builds, 1); add(b.vertices, static_cast<std::uint64_t>(vertices));
    add(b.euler_entries, static_cast<std::uint64_t>(euler));
    add(b.sparse_cells, sparse_cells(blocks));
}
inline void query(int vertices, std::size_t euler, int blocks, Branch branch,
                  int middle_level = -1) {
    require(active != nullptr, "LCA diagnostic missing recorder");
    require(euler > 0, "LCA diagnostic Euler domain");
    const unsigned kind = static_cast<unsigned>(branch);
    require(kind < 3, "LCA diagnostic branch domain");
    require(branch == Branch::middle ? middle_level >= 0 && middle_level < 32 : middle_level == -1,
            "LCA diagnostic middle-level domain");
    auto& b = bucket(vertices);
    add(b.queries[kind], 1);
    add(b.query_weighted_vertices[kind], static_cast<std::uint64_t>(vertices));
    add(b.query_weighted_euler_entries[kind], static_cast<std::uint64_t>(euler));
    add(b.query_weighted_sparse_cells[kind], sparse_cells(blocks));
    if (branch == Branch::middle) add(b.middle_levels[static_cast<unsigned>(middle_level)], 1);
}
class ScopedStats {
    Stats* previous_;
public:
    explicit ScopedStats(Stats& stats) : previous_(active) {
        require(active == nullptr, "LCA diagnostic nested recorder");
        active = &stats;
    }
    ~ScopedStats() { active = previous_; }
    ScopedStats(const ScopedStats&) = delete;
    ScopedStats& operator=(const ScopedStats&) = delete;
};
} // namespace kkt_lca_diagnostic
#endif
