#include "../contraction_hotset_replay/replay.hpp"
#include "../memory_calibration/rusage_observer.hpp"
#include <array>
#include <ctime>
#include <iostream>
#include <mach/mach_time.h>
#include <numeric>
#include <sys/sysctl.h>
#include <unistd.h>

namespace {
using namespace contraction_hotset;
using contraction_replay::fixture;

uint64_t nanoseconds(clockid_t clock) {
    timespec t{};
    require(clock_gettime(clock, &t) == 0, "clock failed");
    return uint64_t(t.tv_sec)*1000000000 + t.tv_nsec;
}
uint64_t continuous_ns() {
    static const auto timebase = [] {
        mach_timebase_info_data_t data{};
        require(mach_timebase_info(&data)==KERN_SUCCESS && data.denom, "invalid timebase");
        return data;
    }();
    return static_cast<uint64_t>(static_cast<__uint128_t>(mach_continuous_time()) *
        timebase.numer / timebase.denom);
}
constexpr int n=65536;
constexpr size_t line_bytes=128;
constexpr size_t page_bytes=16384;
constexpr std::array<const char*,4> names{"original","within_page","global","rotated"};

std::vector<int> page_order(const Replay& replay) {
    auto page_of = [&](int slot) {
        return reinterpret_cast<uintptr_t>(&replay.map[slot])/page_bytes;
    };
    std::vector<int> order(replay.map.size());
    std::iota(order.begin(),order.end(),0);
    for(auto start=order.begin(); start!=order.end();) {
        const auto page=page_of(*start);
        const auto end=std::find_if(start,order.end(),[&](int v) { return page_of(v)!=page; });
        std::stable_partition(start,end,[&](int v){ return replay.incidence[v]>1; });
        start=end;
    }
    for(size_t slot=0;slot<order.size();++slot)
        require(page_of(slot)==page_of(order[slot]),"changed page reference");
    return order;
}

void run(unsigned seed,bool reverse) {
    uint64_t line=0; size_t len=sizeof(line);
    require(sysctlbyname("hw.cachelinesize",&line,&len,nullptr,0)==0 &&
        line==line_bytes && getpagesize()==page_bytes,"unexpected geometry");
    Trace trace(fixture("leaf_hierarchy4",n,seed));
    Replay replay(trace);
    require(trace.eligible() && replay.hot.size()==n/4 && replay.edges.size()==32*n &&
        replay.hot_loads==253ULL*n/4,"wrong trace");
    auto set_order=[&](const std::vector<int>& inverse) {
        std::copy(inverse.begin(),inverse.end(),replay.logical_at.begin());
        for(size_t p=0;p<inverse.size();++p) replay.physical_of[inverse[p]]=p;
        replay.validate_permutation();
    };
    const auto within=page_order(replay);
    require(reinterpret_cast<uintptr_t>(replay.map.data())%page_bytes == 0,
            "expected page aligned map for offset rotation");
    auto rotated=within;
    constexpr size_t page_slots=page_bytes/sizeof(int);
    constexpr size_t quarter_page=page_slots/4;
    for(size_t p=0;p<rotated.size();p+=page_slots) {
        const size_t shift=(p/page_slots)*quarter_page%page_slots;
        std::rotate(rotated.begin()+p,rotated.begin()+p+shift,rotated.begin()+p+page_slots);
    }
    for(size_t slot=0;slot<rotated.size();++slot)
        require(slot/page_slots == size_t(rotated[slot])/page_slots,"rotated page changed");
    const auto global=replay.logical_at;
    std::vector<int> identity(n); std::iota(identity.begin(),identity.end(),0);
    std::array<const std::vector<int>*,4> layouts{&identity,&within,&global,&rotated};
    auto map_base=replay.map.data(); auto edge_base=replay.edges.data();
    kkt_rusage_observer::Observer obs;
    double load=0; getloadavg(&load,1);
    std::cout<<"{\"type\":\"case\",\"n\":"<<n<<",\"m\":"<<replay.edges.size()
        <<",\"seed\":"<<seed<<",\"reverse\":"<<reverse<<",\"page_bytes\":"<<page_bytes
        <<",\"line_bytes\":"<<line_bytes<<",\"map_base\":"<<reinterpret_cast<uintptr_t>(map_base)
        <<",\"graph_fingerprint\":"<<trace.input_fingerprint<<",\"load1\":"<<load<<"}\n";
    std::array<int,8> order{0,5,2,7,1,4,3,6};
    if(reverse) std::reverse(order.begin(),order.end());
    (void)continuous_ns();
    for(int rep=-1;rep<8;++rep) for(int pos=0;pos<8;++pos) {
        const int index=order[(pos+std::max(0,rep))%8];
        const auto& kernel=specs[index/4]; const int layout=index%4;
        set_order(*layouts[layout]);
        const auto footprint=replay.footprint(true,line_bytes,page_bytes);
        std::array<size_t,page_bytes/line_bytes> columns{};
        std::vector<bool> hot_line(n*sizeof(int)/line_bytes);
        for(int v:replay.hot) {
            size_t line_index=size_t(replay.physical_of[v])*sizeof(int)/line_bytes;
            if(!hot_line[line_index]) {hot_line[line_index]=true; ++columns[line_index%columns.size()];}
        }
        const auto peak=*std::max_element(columns.begin(),columns.end());
        const auto hot_offsets=std::count_if(columns.begin(),columns.end(),[](size_t c){return c>0;});
        replay.prepare(true,kernel.decoded);
        const auto before=kkt_rusage_observer::read(obs.pid);
        auto c0=continuous_ns(), w0=nanoseconds(CLOCK_MONOTONIC_RAW), t0=nanoseconds(CLOCK_PROCESS_CPUTIME_ID);
        const auto sum=kernel.function(replay.edges.data(),replay.edges.size(),map_base,replay.degree.data());
        auto t1=nanoseconds(CLOCK_PROCESS_CPUTIME_ID), w1=nanoseconds(CLOCK_MONOTONIC_RAW), c1=continuous_ns();
        const auto after=kkt_rusage_observer::read(obs.pid);
        bool valid=obs.valid_pair(before,after) && t1>t0 && w1>w0 && c1>=c0 &&
            before.after_ns<=w0 && w1<=after.before_ns;
        uint64_t gap=c1-c0>=w1-w0 ? (c1-c0)-(w1-w0) : (w1-w0)-(c1-c0);
        valid=valid && gap<10000000ULL+(w1-w0)/100;
        replay.validate(true,kernel,sum);
        require(map_base==replay.map.data() && edge_base==replay.edges.data(),"moved buffer");
        std::cout<<"{\"type\":\"call\",\"rep\":"<<rep<<",\"pos\":"<<pos<<",\"kernel\":\""
            <<kernel.name<<"\",\"layout\":\""<<names[layout]<<"\",\"hot_lines\":"<<footprint.lines
            <<",\"peak_lines_per_hot_offset\":"<<peak<<",\"hot_offsets\":"<<hot_offsets
            <<",\"hot_pages\":"<<footprint.pages<<",\"cpu_ns\":"<<t1-t0<<",\"wall_ns\":"<<w1-w0
            <<",\"guard\":"<<valid<<",\"observation\":";
        obs.print_pair(std::cout,before,after,valid); std::cout<<"}\n"<<std::flush;
        require(valid,"invalid measurement"); obs.previous=after; obs.have_previous=true;
    }
    std::cout<<"{\"type\":\"complete\",\"calls\":72}\n";
}
}
int main(int argc,char** argv) {
    try {
        require(argc==3,"usage: page_locality SEED forward|reverse");
        const std::string seed=argv[1],order=argv[2];
        require((seed=="19000013" || seed=="19000043") && (order=="forward" || order=="reverse"),"unknown case");
        std::cout<<std::boolalpha;
        run(std::stoul(seed),order=="reverse");
    } catch (const std::exception& err) { std::cerr<<err.what()<<'\n';return 1; }
}
