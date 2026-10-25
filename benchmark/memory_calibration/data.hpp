#pragma once
#include "kernels.hpp"
#include <algorithm>
#include <cstdlib>
#include <limits>
#include <memory>
#include <stdexcept>
#include <vector>

namespace memory_calibration {
inline void require(bool okay, const char* message) {
    if (!okay) throw std::runtime_error(message);
}
constexpr std::size_t alignment = 65536;
constexpr std::uint64_t default_loads = UINT64_C(1)<<24;
constexpr std::uint64_t maximum_loads = UINT64_C(1)<<28;
constexpr std::size_t maximum_elements = std::size_t{1}<<24;

class Array {
    std::uint32_t* pointer_ = nullptr;
public:
    explicit Array(std::size_t n) {
        require(n>=8 && n<=maximum_elements && (n&(n-1))==0, "invalid array length");
        void* raw=nullptr;
        require(posix_memalign(&raw,alignment,n*sizeof(std::uint32_t))==0 && raw, "allocation failed");
        pointer_=static_cast<std::uint32_t*>(raw);
        std::uninitialized_value_construct_n(pointer_,n);
    }
    ~Array() { std::free(pointer_); }
    Array(const Array&)=delete;Array& operator=(const Array&)=delete;
    std::uint32_t* data() { return pointer_; }
    const std::uint32_t* data() const { return pointer_; }
    std::uint32_t& operator[](std::size_t i) { return pointer_[i]; }
    std::uint32_t operator[](std::size_t i) const { return pointer_[i]; }
};

// Defined unsigned arithmetic; generation is outside every observation.
class Random {
    std::uint64_t state_;
public:
    explicit Random(std::uint64_t seed):state_(seed) {}
    std::uint64_t next() {
        auto z=(state_+=UINT64_C(0x9e3779b97f4a7c15));
        z=(z^(z>>30))*UINT64_C(0xbf58476d1ce4e5b9);
        z=(z^(z>>27))*UINT64_C(0x94d049bb133111eb);
        return z^(z>>31);
    }
    std::uint64_t below(std::uint64_t bound) {
        require(bound>0,"zero random bound");
        const auto threshold=(std::uint64_t{0}-bound)%bound;
        for (;;) { auto x=next();if(x>=threshold)return x%bound; }
    }
};

inline void validate(const std::uint32_t* next,const std::uint32_t* order,std::size_t n) {
    require(n>=8 && n<=maximum_elements && (n&(n-1))==0,"invalid oracle length");
    std::vector<std::uint64_t> seen((n+63)/64,0);
    auto mark=[&](std::uint32_t v) {
        require(v<n,"index outside target");
        const auto bit=UINT64_C(1)<<(v%64);
        require((seen[v/64]&bit)==0,"duplicate permutation/cycle vertex");
        seen[v/64]|=bit;
    };
    for(std::size_t j=0;j<n;++j)mark(order[j]);
    for(std::size_t j=0;j<n;++j)
        require(next[order[j]]==order[(j+1)&(n-1)],"cycle/permutation relation mismatch");
    std::fill(seen.begin(),seen.end(),0);
    auto head=order[0];
    for(std::size_t j=0;j<n;++j) { mark(head);head=next[head]; }
    require(head==order[0],"cycle does not close");
}

struct Data {
    const std::size_t n;
    Array next,order;
    Heads heads{};
    Data(std::size_t count,std::uint64_t seed):n(count),next(count),order(count) {
        for(std::size_t i=0;i<n;++i)order[i]=static_cast<std::uint32_t>(i);
        Random random(seed);
        for(std::size_t i=n;i>1;--i)std::swap(order[i-1],order[random.below(i)]);
        for(std::size_t j=0;j<n;++j)next[order[j]]=order[(j+1)&(n-1)];
        validate(next.data(),order.data(),n);
        for(std::size_t lane=0;lane<8;++lane)heads[lane]=order[lane*(n/8)];
    }
    std::uint64_t fingerprint() const {
        std::uint64_t h=UINT64_C(1469598103934665603);
        for(std::size_t i=0;i<n;++i) {
            h=(h^next[i])*UINT64_C(1099511628211);
            h=(h^order[i])*UINT64_C(1099511628211);
        }
        return h;
    }
};

inline std::array<Result,4> expected(const Data& data,std::uint64_t loads) {
    require(loads>0 && loads<=maximum_loads && loads%8==0,"invalid load count");
    const auto n=data.n,mask=n-1;
    const std::uint64_t all=std::uint64_t(n)*(n-1)/2;
    auto cycle_sum=[&](std::size_t first,std::uint64_t steps) {
        auto sum=(steps/n)*all;
        for(std::size_t j=1;j<=steps%n;++j)sum+=data.order[(first+j)&mask];
        return sum;
    };
    std::array<Result,4> out{};
    out[0].checksum=cycle_sum(0,loads);
    out[0].tails[0]=data.order[loads&mask];
    for(std::size_t lane=0;lane<8;++lane) {
        const auto first=lane*(n/8);
        const auto steps=loads/8;
        out[1].checksum+=cycle_sum(first,steps);
        out[1].tails[lane]=data.order[(first+steps)&mask];
    }
    out[2].checksum=out[0].checksum;
    // Independent physical-order sum derived from the permutation relation,
    // not by reading next in the scan kernel's order.
    out[3].checksum=(loads/n)*all;
    for(std::size_t j=0;j<n;++j)
        if(data.order[j]<loads%n)out[3].checksum+=data.order[(j+1)&mask];
    return out;
}
inline constexpr Kernel kernels[]={chase1,chase8,indexed8,scan8};
inline constexpr const char* names[]={"chase1","chase8","indexed8","scan8"};
} // namespace memory_calibration
