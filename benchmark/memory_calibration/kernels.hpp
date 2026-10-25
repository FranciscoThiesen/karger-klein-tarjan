#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace memory_calibration {
struct Result {
    std::uint64_t checksum = 0;
    std::array<std::uint32_t, 8> tails{};
    bool operator==(const Result& other) const {
        return checksum == other.checksum && tails == other.tails;
    }
};
using Heads = std::array<std::uint32_t, 8>;
using Kernel = Result (*)(const std::uint32_t*, const std::uint32_t*, std::size_t,
                         std::uint64_t, const Heads&);
// Preconditions, checked outside observations: n is a power of two >=8,
// loads is positive and divisible by8; both arrays have n live elements;
// next is a single permutation cycle and all heads are valid indices.
Result chase1(const std::uint32_t*, const std::uint32_t*, std::size_t, std::uint64_t, const Heads&);
Result chase8(const std::uint32_t*, const std::uint32_t*, std::size_t, std::uint64_t, const Heads&);
Result indexed8(const std::uint32_t*, const std::uint32_t*, std::size_t, std::uint64_t, const Heads&);
Result scan8(const std::uint32_t*, const std::uint32_t*, std::size_t, std::uint64_t, const Heads&);
} // namespace memory_calibration
