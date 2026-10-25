#pragma once
#include "../memory_calibration/data.hpp"
#include <cstring>

namespace page_span {
using memory_calibration::require;
using memory_calibration::Random;
using memory_calibration::Result;
using memory_calibration::Heads;
constexpr std::size_t line_bytes=128, page_bytes=16384, backing_bytes=128*1024*1024;
constexpr std::uint64_t loads_default=UINT64_C(1)<<24;
enum class Mode { dense, sparse };
inline const char* name(Mode mode) { return mode==Mode::dense?"dense":"sparse"; }
inline std::uint32_t physical(std::uint32_t logical,Mode mode) {
    require(logical<8192,"logical index outside mapping");
    const std::uint64_t bytes=mode==Mode::dense?line_bytes*std::uint64_t(logical):
        page_bytes*std::uint64_t(logical)+line_bytes*((std::uint64_t(logical)*17)%128);
    require(bytes<backing_bytes && bytes%4==0,"physical index outside backing");
    return static_cast<std::uint32_t>(bytes/4);
}
inline std::uint32_t logical(std::uint32_t index,Mode mode,std::size_t k) {
    require(std::uint64_t(index)*4<backing_bytes,"decoded index outside backing");
    std::uint32_t vertex=0;
    if(mode==Mode::dense) {
        require(index%(line_bytes/4)==0,"dense index is not selected word");vertex=index/(line_bytes/4);
    }else {
        vertex=index/(page_bytes/4);
        require(index%(page_bytes/4)==(line_bytes/4)*((std::uint64_t(vertex)*17)%128),"sparse page offset mismatch");
    }
    require(vertex<k,"decoded logical vertex outside cycle");return vertex;
}
class Backing {
    std::uint32_t* pointer_=nullptr;
public:
    const std::size_t bytes;
    explicit Backing(std::size_t amount):bytes(amount) {
        require(amount>0 && amount<=backing_bytes && amount%page_bytes==0,"invalid backing length");
        void* raw=nullptr;require(posix_memalign(&raw,65536,amount)==0 && raw,"backing allocation failed");
        pointer_=static_cast<std::uint32_t*>(raw);
        std::uninitialized_value_construct_n(pointer_,amount/4);
    }
    ~Backing() { std::free(pointer_); }
    Backing(const Backing&)=delete;Backing& operator=(const Backing&)=delete;
    std::uint32_t* data() { return pointer_; }
    const std::uint32_t* data() const { return pointer_; }
};
struct Cycle {
    const std::size_t k;
    std::vector<std::uint32_t> order;
    Cycle(std::size_t count,std::uint64_t seed):k(count),order(count) {
        require(k>=8 && k<=8192 && (k&(k-1))==0,"invalid active line count");
        for(std::size_t i=0;i<k;++i)order[i]=static_cast<std::uint32_t>(i);
        Random random(seed);
        for(std::size_t i=k;i>1;--i)std::swap(order[i-1],order[random.below(i)]);
        validate_order();
    }
    void validate_order() const {
        std::vector<bool> seen(k,false);
        for(auto vertex:order) { require(vertex<k && !seen[vertex],"invalid logical permutation");seen[vertex]=true; }
    }
    std::uint64_t fingerprint() const {
        std::uint64_t h=UINT64_C(14695981039346656037);
        for(auto v:order)h=(h^v)*UINT64_C(1099511628211);
        return h;
    }
    Heads heads(Mode mode) const { Heads h{};h[0]=physical(order[0],mode);return h; }
    void encode(Backing& backing,Mode mode) const {
        require(backing.bytes>=k*page_bytes,"backing too small for sparse map");
        for(std::size_t j=0;j<k;++j)backing.data()[physical(order[j],mode)]=physical(order[(j+1)&(k-1)],mode);
    }
    void validate(const Backing& backing,Mode mode) const {
        validate_order();
        for(std::size_t j=0;j<k;++j)require(backing.data()[physical(order[j],mode)]==physical(order[(j+1)&(k-1)],mode),"physical edge differs from logical cycle");
        std::vector<bool> seen(k,false);auto at=physical(order[0],mode);
        for(std::size_t j=0;j<k;++j) {
            auto v=logical(at,mode,k);require(!seen[v],"physical cycle repeated early");seen[v]=true;at=backing.data()[at];
        }
        require(at==physical(order[0],mode),"physical cycle failed to close");
    }
    Result expected(Mode mode,std::uint64_t loads) const {
        require(loads>0 && loads<=(UINT64_C(1)<<28),"invalid oracle load count");
        std::uint64_t cycle_sum=0;
        // Sum physical addresses over logical vertices, independently of edge encoding.
        for(std::size_t v=0;v<k;++v)cycle_sum+=physical(static_cast<std::uint32_t>(v),mode);
        Result result;result.checksum=(loads/k)*cycle_sum;
        for(std::size_t j=1;j<=loads%k;++j)result.checksum+=physical(order[j&(k-1)],mode);
        result.tails[0]=physical(order[loads&(k-1)],mode);return result;
    }
};
}
