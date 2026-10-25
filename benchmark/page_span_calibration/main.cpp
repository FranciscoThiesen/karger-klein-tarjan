#include "data.hpp"
#include "../memory_calibration/rusage_observer.hpp"
#include <charconv>
#include <iostream>
#include <string>
#include <sys/sysctl.h>
#include <sys/utsname.h>

namespace {
using namespace page_span;
volatile std::uint64_t sink=0;
std::uint64_t clock_ns(clockid_t id) {
    timespec t{};require(clock_gettime(id,&t)==0 && t.tv_sec>=0 && t.tv_nsec>=0 && t.tv_nsec<1000000000,"clock failure");
    require(std::uint64_t(t.tv_sec)<=(UINT64_MAX-std::uint64_t(t.tv_nsec))/1000000000,"clock overflow");
    return std::uint64_t(t.tv_sec)*UINT64_C(1000000000)+std::uint64_t(t.tv_nsec);
}
std::uint64_t number(const char* text) {
    std::uint64_t out=0;const auto end=text+std::strlen(text);const auto parsed=std::from_chars(text,end,out);
    require(parsed.ec==std::errc{} && parsed.ptr==end && text!=end,"invalid integer");return out;
}
std::uint64_t sysctl_integer(const char* key) {
    unsigned char bytes[8]{};std::size_t size=8;
    require(sysctlbyname(key,bytes,&size,nullptr,0)==0 && (size==4 || size==8),"required sysctl unavailable");
    if(size==4) { std::uint32_t x=0;std::memcpy(&x,bytes,4);return x; }
    std::uint64_t x=0;std::memcpy(&x,bytes,8);return x;
}
struct Geometry {
    std::uint64_t line,page,translated,l1[2],l2[2],sharing[2];
    Geometry() {
        utsname u{};require(uname(&u)==0 && std::string(u.machine)=="arm64","native arm64 required");
        translated=sysctl_integer("sysctl.proc_translated");line=sysctl_integer("hw.cachelinesize");page=sysctl_integer("hw.pagesize");
        require(translated==0 && line==line_bytes && page==page_bytes && getpagesize()==page_bytes,"requires native128B line/16KiB page geometry");
        for(int i=0;i<2;++i) {
            const auto prefix="hw.perflevel"+std::to_string(i)+".";
            l1[i]=sysctl_integer((prefix+"l1dcachesize").c_str());l2[i]=sysctl_integer((prefix+"l2cachesize").c_str());
            sharing[i]=sysctl_integer((prefix+"cpusperl2").c_str());require(l1[i]>0 && l2[i]>0 && sharing[i]>0,"invalid cache geometry");
        }
    }
    void print(std::ostream& o) const {
        o<<"{\"compiled_arch\":\"arm64\",\"uname_machine\":\"arm64\",\"sysctl_proc_translated\":"<<translated
         <<",\"cache_line_bytes\":"<<line<<",\"hw_pagesize_bytes\":"<<page<<",\"getpagesize_bytes\":"<<getpagesize()<<",\"perflevels\":[";
        for(int i=0;i<2;++i) { if(i)o<<',';o<<"{\"index\":"<<i<<",\"l1d_bytes\":"<<l1[i]<<",\"l2_bytes\":"<<l2[i]<<",\"cpus_per_l2\":"<<sharing[i]<<'}'; }
        o<<"]}";
    }
};
void check(const Result& a,const Result& b) { require(a==b,"physical checksum/tail oracle mismatch"); }
template<class F>void negative(F f) {
    bool failed=false;try { f(); }catch(const std::runtime_error&) { failed=true; }require(failed,"negative fixture accepted");
}
void self_test() {
    std::uint64_t cases=0,calls=0;
    for(std::size_t k:{8u,16u,128u})for(std::uint64_t seed:{UINT64_C(0),UINT64_C(17),UINT64_MAX}) {
        Backing backing(k*page_bytes);Cycle cycle(k,seed);const auto fingerprint=cycle.fingerprint();
        for(auto mode:{Mode::dense,Mode::sparse,Mode::dense,Mode::sparse}) {
            cycle.encode(backing,mode);cycle.validate(backing,mode);
            for(auto loads:{UINT64_C(8),std::uint64_t(k),std::uint64_t(k+8),std::uint64_t(3*k)}) {
                const auto result=memory_calibration::chase1(backing.data(),nullptr,backing.bytes/4,loads,cycle.heads(mode));
                check(result,cycle.expected(mode,loads));++calls;
            }
            cycle.validate(backing,mode);require(cycle.fingerprint()==fingerprint,"logical permutation changed");++cases;
        }
        for(std::size_t v=0;v<k;++v)for(auto mode:{Mode::dense,Mode::sparse})
            require(logical(physical(static_cast<std::uint32_t>(v),mode),mode,k)==v,"mapping inverse");
    }
    Backing backing(16*page_bytes);Cycle cycle(16,29);
    cycle.encode(backing,Mode::sparse);const auto head=cycle.heads(Mode::sparse)[0];const auto saved=backing.data()[head];
    backing.data()[head]=head;negative([&]{cycle.validate(backing,Mode::sparse);});backing.data()[head]=saved;
    backing.data()[head]=UINT32_MAX;negative([&]{cycle.validate(backing,Mode::sparse);});backing.data()[head]=saved;
    const auto saved_order=cycle.order[0];cycle.order[0]=cycle.order[1];negative([&]{cycle.validate_order();});cycle.order[0]=saved_order;
    negative([]{logical(1,Mode::dense,16);});negative([]{logical(1,Mode::sparse,16);});negative([]{physical(8192,Mode::sparse);});
    auto result=cycle.expected(Mode::dense,32);auto wrong=result;++wrong.checksum;negative([&]{check(wrong,result);});
    wrong=result;wrong.tails[0]^=1;negative([&]{check(wrong,result);});
    require(cases==36 && calls==144,"self-test schedule");
    std::cout<<"PASS page_span_calibration cases=36 kernel_calls=144 negative_cases=8\n";
}
}
int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string(argv[1])=="--self-test") { self_test();return 0; }
        require(argc==5,"usage: page_span_calibration --lines K --seed S | --self-test");
        std::uint64_t k=0,seed=0;bool have_k=false,have_seed=false;
        for(int i=1;i<argc;i+=2) {
            const std::string flag(argv[i]);const auto value=number(argv[i+1]);
            if(flag=="--lines") { require(!have_k,"duplicate --lines");k=value;have_k=true; }
            else if(flag=="--seed") { require(!have_seed,"duplicate --seed");seed=value;have_seed=true; }
            else require(false,"unknown argument");
        }
        require(have_k && have_seed && (k==128 || k==512 || k==2048 || k==8192),"fixed line-count matrix required");
        const Geometry geometry;Backing backing(backing_bytes);Cycle cycle(k,seed);
        const auto fingerprint=cycle.fingerprint();kkt_rusage_observer::Observer observer;
        memory_calibration::Kernel function=memory_calibration::chase1;
        const auto base=reinterpret_cast<std::uintptr_t>(backing.data());require(base%65536==0,"backing alignment");
        std::cout<<"{\"schema\":\"page_span_metadata_v1\",\"seed\":"<<seed<<",\"active_lines\":"<<k
                 <<",\"active_cacheline_bytes\":"<<k*line_bytes<<",\"active_word_bytes\":"<<4*k
                 <<",\"backing_bytes\":"<<backing.bytes<<",\"backing_base\":"<<base
                 <<",\"kernel_address\":"<<reinterpret_cast<std::uintptr_t>(function)<<",\"loads_per_call\":"<<loads_default
                 <<",\"fingerprint\":"<<fingerprint<<",\"rows\":10,\"rounds\":4,\"geometry\":";
        geometry.print(std::cout);std::cout<<",\"validation\":\"pass\"}\n"<<std::flush;
        std::size_t position=0;
        for(int round=-1;round<4;++round)for(int slot=0;slot<2;++slot) {
            const int choice=round<0?slot:(slot+(round%2))%2;const auto mode=choice==0?Mode::dense:Mode::sparse;
            // Maps overlap. Install only this mode before every call; the other is not assumed live.
            cycle.encode(backing,mode);cycle.validate(backing,mode);
            const auto heads=cycle.heads(mode);const auto oracle=cycle.expected(mode,loads_default);
            const auto warm=function(backing.data(),nullptr,backing.bytes/4,k,heads);check(warm,cycle.expected(mode,k));sink=warm.checksum;
            Result result;const auto before=kkt_rusage_observer::read(observer.pid);
            const auto utc_start=clock_ns(CLOCK_REALTIME),cpu_start=clock_ns(CLOCK_PROCESS_CPUTIME_ID),wall_start=clock_ns(CLOCK_MONOTONIC_RAW);
            result=function(backing.data(),nullptr,backing.bytes/4,loads_default,heads);
            const auto wall_end=clock_ns(CLOCK_MONOTONIC_RAW),cpu_end=clock_ns(CLOCK_PROCESS_CPUTIME_ID),utc_end=clock_ns(CLOCK_REALTIME);
            const auto after=kkt_rusage_observer::read(observer.pid);const bool valid=observer.valid_pair(before,after);
            if(!valid) { observer.print_pair(std::cerr,before,after,false);std::cerr<<'\n'; }
            require(valid && wall_end>wall_start && cpu_end>cpu_start && utc_end>=utc_start,"counter/clock failure");
            observer.previous=after;observer.have_previous=true;sink=result.checksum;
            check(result,oracle);cycle.validate(backing,mode);require(cycle.fingerprint()==fingerprint,"input permutation changed");
            const auto span=std::uint64_t(physical(static_cast<std::uint32_t>(k-1),mode))*4+line_bytes;
            std::cout<<"{\"schema\":\"page_span_call_v1\",\"position\":"<<position++<<",\"round\":"<<round<<",\"mode_position\":"<<slot
                     <<",\"mode\":\""<<name(mode)<<"\",\"warmup\":"<<(round<0?"true":"false")<<",\"seed\":"<<seed<<",\"active_lines\":"<<k
                     <<",\"active_cacheline_bytes\":"<<k*line_bytes<<",\"active_word_bytes\":"<<k*4
                     <<",\"active_pages\":"<<(mode==Mode::dense?(k*line_bytes+page_bytes-1)/page_bytes:k)
                     <<",\"address_span_bytes\":"<<span<<",\"backing_bytes\":"<<backing.bytes<<",\"backing_base\":"<<base
                     <<",\"kernel_address\":"<<reinterpret_cast<std::uintptr_t>(function)<<",\"target_loads\":"<<loads_default
                     <<",\"warm_touch_loads\":"<<k<<",\"warm_touch_checksum\":"<<warm.checksum<<",\"fingerprint\":"<<fingerprint
                     <<",\"checksum\":"<<result.checksum<<",\"head\":"<<heads[0]<<",\"tails\":[";
            for(std::size_t i=0;i<8;++i) { if(i)std::cout<<',';std::cout<<result.tails[i]; }
            std::cout<<"],\"wall_clock\":\"CLOCK_MONOTONIC_RAW\",\"wall_ns\":"<<wall_end-wall_start<<",\"cpu_ns\":"<<cpu_end-cpu_start
                     <<",\"utc_start_ns\":"<<utc_start<<",\"utc_end_ns\":"<<utc_end<<",\"rusage\":";
            observer.print_pair(std::cout,before,after,true);std::cout<<",\"oracle\":\"pass\",\"validation\":\"pass\"}\n"<<std::flush;
        }
        require(position==10,"row count");return 0;
    }catch(const std::exception& e) { std::cerr<<"page_span_calibration: "<<e.what()<<'\n';return 1; }
}
