#ifndef KKT_EXPERIMENTAL_PREFIX_LABEL_DEPTH_HPP
#define KKT_EXPERIMENTAL_PREFIX_LABEL_DEPTH_HPP
// First experiment: retain the complete depth RMQ and add a word-query path.
#include "experimental_depth_queries.hpp"
#include <climits>
#include <limits>
#include <type_traits>

#if !defined(__clang__) && !defined(__GNUC__)
#error "Prefix-label depth queries require Clang or GCC bit operations"
#endif
namespace verifier_detail {
struct prefix_depth_label {
    std::uint64_t code = 0, boundaries = 0;
};
static_assert(CHAR_BIT == 8 && sizeof(int) == 4 &&
              std::numeric_limits<int>::digits == 31 &&
              std::numeric_limits<unsigned long long>::digits == 64 &&
              sizeof(prefix_depth_label) == 16 &&
              std::is_standard_layout<prefix_depth_label>::value,
              "Prefix labels require signed32 indices and two uint64 words");
namespace prefix_label_detail {
inline unsigned bit_width(std::uint64_t value) {
    return value == 0 ? 0u : 64u - static_cast<unsigned>(__builtin_clzll(value));
}
inline unsigned ceil_log2(std::uint64_t value) {
    return value <= 1 ? 0u : bit_width(value - 1);
}
inline std::uint64_t common_prefix_mask(std::uint64_t difference) {
    if (difference == 0) return std::numeric_limits<std::uint64_t>::max();
    const unsigned common = 64u - bit_width(difference);
    return common == 0 ? 0 : std::numeric_limits<std::uint64_t>::max() << (64u - common);
}
// Positive edge width; return65 before any unsafe shift, even after overflow.
inline unsigned append(prefix_depth_label parent, unsigned used,
                       std::uint64_t edge, unsigned width, prefix_depth_label& child) {
    assert(width > 0);
    if (used > 64 || width > 64u - used) { child = {}; return 65; }
    assert(width == 64 || (edge >> width) == 0);
    const unsigned length = used + width; // 1..64, so shift is 0..63.
    const unsigned shift = 64u - length;
    child = {parent.code | (edge << shift),
             parent.boundaries | (std::uint64_t(1) << shift)};
    return length;
}
inline int query(prefix_depth_label left, prefix_depth_label right) {
    return __builtin_popcountll(left.boundaries & right.boundaries &
                               common_prefix_mask(left.code ^ right.code));
}
} // namespace prefix_label_detail

class prefix_label_depth_lca {
    int n = 0;
    depth_lca reference;
    std::vector<prefix_depth_label> labels;
    bool eligible = false;
    unsigned maximum_bits = 0; //65 means at least one path exceeded the word.

    std::uint64_t leaf_weights(const std::vector<std::vector<int>>& graph,
                               int vertex, int parent, std::vector<std::uint64_t>& weights) {
        KKT_WORK_ADD(lca_block_scan_visits, 1);
        std::uint64_t sum = 0;
        for (int child : graph[vertex]) {
            if (child == parent) continue;
            sum += leaf_weights(graph, child, vertex, weights);
            // Valid-tree contract: disjoint descendant leaves are at most n.
            assert(sum <= static_cast<std::uint64_t>(n));
        }
        return weights[vertex] = sum == 0 ? 1 : sum;
    }
    void encode(const std::vector<std::vector<int>>& graph, int vertex, int parent,
                const std::vector<std::uint64_t>& weights,
                prefix_depth_label label, unsigned used) {
        KKT_WORK_ADD(lca_block_scan_visits, 1);
        labels[vertex] = label;
        maximum_bits = std::max(maximum_bits, used);
        if (used == 65) eligible = false;
        const std::uint64_t total = weights[vertex];
        std::uint64_t offset = 0;
        for (int child : graph[vertex]) {
            if (child == parent) continue;
            const std::uint64_t weight = weights[child];
            assert(weight > 0 && offset <= total && weight <= total - offset);
            std::uint64_t edge = 0;
            unsigned width = 1;
            // Equal leaf weights mean this is the only rooted child.
            if (weight != total) {
                const unsigned bits = prefix_label_detail::bit_width(weight);
                const unsigned k = bits > 1 ? bits - 2 : 0;
                const std::uint64_t unit = std::uint64_t(1) << k;
                const std::uint64_t delta = (unit - (offset & (unit - 1))) & (unit - 1);
                const std::uint64_t start = offset + delta;
                assert(start >= offset && start + unit <= offset + weight);
                width = prefix_label_detail::ceil_log2(total) - k;
                edge = start >> k;
            }
            prefix_depth_label child_label;
            const unsigned child_used = prefix_label_detail::append(label, used, edge, width, child_label);
            // Visit every node, including after overflow; no partial-label queries.
            encode(graph, child, vertex, weights, child_label, child_used);
            offset += weight;
        }
        assert(offset == 0 || offset == total);
    }
    void prepare_labels(const std::vector<std::vector<int>>& graph, int root) {
        KKT_PHASE(lca_build);
        labels.assign(n, prefix_depth_label{});
        std::vector<std::uint64_t> weights(n, 0);
        KKT_WORK_ADD(initialized_slots, 3ULL * n); // Two record fields plus scratch.
        eligible = true;
        leaf_weights(graph, root, -1, weights);
        encode(graph, root, -1, weights, {}, 0);
        // Scratch is destroyed while this lca_build phase is still active.
    }
public:
    prefix_label_depth_lca() = default;
    prefix_label_depth_lca(int count, const std::vector<std::vector<int>>& graph, int root)
        : n(count), reference(count, graph, root) {
        // The unchanged reference constructor establishes the existing contract.
        prepare_labels(graph, root);
    }
    bool word_eligible() const { return eligible; }
    unsigned maximum_label_bits() const { return maximum_bits; }
    const prefix_depth_label& label_words(int vertex) const {
        assert(eligible && vertex >= 0 && vertex < n);
        return labels[vertex];
    }
    int query_depth(int left, int right) const {
        if (!eligible) return reference.query_depth(left, right); // Charges once.
        KKT_WORK_ADD(lca_queries, 1);
        assert(left >= 0 && left < n && right >= 0 && right < n);
        return prefix_label_detail::query(labels[left], labels[right]);
    }
};
} // namespace verifier_detail
#endif
