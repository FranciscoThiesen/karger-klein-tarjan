#include "kernels.hpp"

namespace memory_calibration {
__attribute__((noinline)) Result chase1(const std::uint32_t* next, const std::uint32_t*,
        std::size_t, std::uint64_t loads, const Heads& heads) {
    Result out;
    auto head = heads[0];
    for (std::uint64_t i = 0; i < loads; ++i) {
        head = next[head];
        out.checksum += head;
    }
    out.tails[0] = head;
    return out;
}

__attribute__((noinline)) Result chase8(const std::uint32_t* next, const std::uint32_t*,
        std::size_t, std::uint64_t loads, const Heads& heads) {
    auto h0=heads[0],h1=heads[1],h2=heads[2],h3=heads[3];
    auto h4=heads[4],h5=heads[5],h6=heads[6],h7=heads[7];
    std::uint64_t s0=0,s1=0,s2=0,s3=0,s4=0,s5=0,s6=0,s7=0;
    for (std::uint64_t i = 0; i < loads; i += 8) {
        h0=next[h0];h1=next[h1];h2=next[h2];h3=next[h3];
        h4=next[h4];h5=next[h5];h6=next[h6];h7=next[h7];
        s0+=h0;s1+=h1;s2+=h2;s3+=h3;s4+=h4;s5+=h5;s6+=h6;s7+=h7;
    }
    return {s0+s1+s2+s3+s4+s5+s6+s7, {h0,h1,h2,h3,h4,h5,h6,h7}};
}

__attribute__((noinline)) Result indexed8(const std::uint32_t* next, const std::uint32_t* order,
        std::size_t n, std::uint64_t loads, const Heads&) {
    std::uint64_t s0=0,s1=0,s2=0,s3=0,s4=0,s5=0,s6=0,s7=0;
    std::size_t pos=0;
    for (std::uint64_t i = 0; i < loads; i += 8) {
        s0+=next[order[pos]];s1+=next[order[pos+1]];
        s2+=next[order[pos+2]];s3+=next[order[pos+3]];
        s4+=next[order[pos+4]];s5+=next[order[pos+5]];
        s6+=next[order[pos+6]];s7+=next[order[pos+7]];
        pos=(pos+8)&(n-1);
    }
    return {s0+s1+s2+s3+s4+s5+s6+s7, {}};
}

__attribute__((noinline)) Result scan8(const std::uint32_t* next, const std::uint32_t*,
        std::size_t n, std::uint64_t loads, const Heads&) {
    std::uint64_t s0=0,s1=0,s2=0,s3=0,s4=0,s5=0,s6=0,s7=0;
    std::size_t pos=0;
    for (std::uint64_t i = 0; i < loads; i += 8) {
        s0+=next[pos];s1+=next[pos+1];s2+=next[pos+2];s3+=next[pos+3];
        s4+=next[pos+4];s5+=next[pos+5];s6+=next[pos+6];s7+=next[pos+7];
        pos=(pos+8)&(n-1);
    }
    return {s0+s1+s2+s3+s4+s5+s6+s7, {}};
}
} // namespace memory_calibration
