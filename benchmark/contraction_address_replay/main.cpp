#include "trace.hpp"
#include "../memory_calibration/rusage_observer.hpp"
#include <charconv>
#include <cstring>
#include <iostream>
#include <string>
#include <sys/sysctl.h>
#include <sys/utsname.h>

namespace {
using namespace contraction_replay;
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
        require(translated==0 && line==128 && page==16384 && getpagesize()==16384,"requires native128B line/16KiB page geometry");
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
template<class F>void negative(F f) { bool failed=false;try { f(); }catch(const std::runtime_error&) { failed=true; }require(failed,"negative fixture accepted"); }
void self_test() {
    std::vector<problem> inputs;
    inputs.emplace_back(0,std::vector<Edge>{});inputs.emplace_back(1,std::vector<Edge>{});
    inputs.emplace_back(2,std::vector<Edge>{{0,1,1,0}});
    inputs.emplace_back(6,std::vector<Edge>{{0,1,1,0},{2,3,2,1}});
    inputs.emplace_back(8,std::vector<Edge>{{0,1,1,0},{2,3,2,1},{4,5,3,2},{6,7,4,3},{1,2,10,4},{3,4,11,5},{5,6,12,6},{0,7,13,7},{1,2,14,8}});
    inputs.emplace_back(7,std::vector<Edge>{{0,0,-5,0},{1,2,-4,1},{3,4,-3,2},{2,3,5,3},{0,1,6,4},{4,5,7,5}});
    for(const auto& family:{"leaf_hierarchy4","leaf_shuffled4","gnm_random"})for(unsigned seed:{19000013u,19000043u})inputs.push_back(fixture(family,1024,seed));
    std::size_t cases=0,calls=0,terminal=0;
    for(auto& p:inputs) {
        Trace trace(std::move(p));++cases;
        if(!trace.eligible()) { ++terminal;continue; }
        Replay replay(trace);const auto edge_base=replay.edges.data();const auto map_base=replay.map.data(),degree_base=replay.degree.data();
        for(int stride:{1,16,16,1}) {
            replay.encode(stride);const auto crossings=degree_pass(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());
            replay.validate(stride,crossings);require(edge_base==replay.edges.data() && map_base==replay.map.data() && degree_base==replay.degree.data(),"replay allocation moved");++calls;
        }
    }
    Trace trace(problem(4,std::vector<Edge>{{0,1,1,0},{2,3,2,1},{1,2,5,2}}));Replay replay(trace);replay.encode(1);
    const auto crossings=degree_pass(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());++calls;replay.validate(1,crossings);
    ++replay.degree[0];negative([&]{replay.validate(1,crossings);});--replay.degree[0];
    negative([&]{replay.validate(1,crossings+1);});
    ++replay.map[0];negative([&]{replay.validate(1,crossings);});--replay.map[0];
    ++replay.edges[0].cost;negative([&]{replay.validate(1,crossings);});--replay.edges[0].cost;
    ++replay.edges[0].from;negative([&]{replay.validate(1,crossings);});--replay.edges[0].from;
    negative([&]{replay.encode(2);});
    negative([]{Trace invalid(problem(2,std::vector<Edge>{{0,1,1,0},{0,1,2,0}}));});
    negative([]{Trace invalid(problem(2,std::vector<Edge>{{0,2,1,0}}));});
    require(cases==12 && terminal==3 && calls==37,"self-test count");
    std::cout<<"PASS contraction_address_replay cases=12 terminal_cases=3 kernel_calls=37 negative_cases=8\n";
}
}
int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string(argv[1])=="--self-test") { self_test();return 0; }
        require(argc==7,"usage: contraction_address_replay --family F --n N --seed S | --self-test");
        std::string family;std::uint64_t n=0,seed=0;bool have_n=false,have_seed=false;
        for(int i=1;i<argc;i+=2) {
            const std::string flag(argv[i]);
            if(flag=="--family") { require(family.empty(),"duplicate family");family=argv[i+1]; }
            else if(flag=="--n") { require(!have_n,"duplicate n");n=number(argv[i+1]);have_n=true; }
            else if(flag=="--seed") { require(!have_seed,"duplicate seed");seed=number(argv[i+1]);have_seed=true; }
            else require(false,"unknown flag");
        }
        require(!family.empty() && have_n && have_seed && (n==16384 || n==262144 || n==1048576) &&
                (seed==19000013 || seed==19000043),"fixed fixture matrix required");
        const Geometry geometry;Trace trace(fixture(family,static_cast<int>(n),static_cast<unsigned>(seed)));
        require(trace.eligible(),"ineligible: production returns before the degree pass");Replay replay(trace);
        const auto edge_base=reinterpret_cast<std::uintptr_t>(replay.edges.data()),map_base=reinterpret_cast<std::uintptr_t>(replay.map.data()),degree_base=reinterpret_cast<std::uintptr_t>(replay.degree.data());
        const auto component_hash=int_fingerprint(trace.component),degree_hash=int_fingerprint(trace.expected_degree);
        Kernel function=degree_pass;kkt_rusage_observer::Observer observer;
        std::cout<<"{\"schema\":\"contraction_address_metadata_v1\",\"trace_scope\":\"root_first_contraction\",\"setup_state\":\"post_encode_and_zero\",\"family\":\""<<family<<"\",\"n\":"<<n<<",\"m\":"<<replay.edges.size()<<",\"graph_seed\":"<<seed
                 <<",\"input_fingerprint\":"<<trace.input_fingerprint<<",\"topology_fingerprint\":"<<trace.topology_fingerprint
                 <<",\"raw_components\":"<<trace.components<<",\"active_components\":"<<trace.active_components<<",\"crossing_edges\":"<<trace.crossings
                 <<",\"selected_count\":"<<trace.selected_count<<",\"selected_fingerprint\":"<<trace.selected_fingerprint<<",\"quotient_fingerprint\":"<<trace.quotient_fingerprint
                 <<",\"component_fingerprint\":"<<component_hash<<",\"degree_fingerprint\":"<<degree_hash<<",\"max_edge_id\":"<<trace.original.max_edge_id
                 <<",\"edge_base\":"<<edge_base<<",\"map_base\":"<<map_base<<",\"degree_base\":"<<degree_base<<",\"map_backing_bytes\":"<<16*n*sizeof(int)
                 <<",\"kernel_address\":"<<reinterpret_cast<std::uintptr_t>(function)<<",\"rows\":10,\"rounds\":4,\"production_quotient_oracle\":\"pass\",\"geometry\":";
        geometry.print(std::cout);std::cout<<",\"validation\":\"pass\"}\n"<<std::flush;
        std::size_t position=0;
        for(int round=-1;round<4;++round)for(int slot=0;slot<2;++slot) {
            const int choice=round<0?slot:(slot+round%2)%2;const int stride=choice==0?1:16;replay.encode(stride);
            std::size_t crossings=0;const auto before=kkt_rusage_observer::read(observer.pid);
            const auto utc_start=clock_ns(CLOCK_REALTIME),cpu_start=clock_ns(CLOCK_PROCESS_CPUTIME_ID),wall_start=clock_ns(CLOCK_MONOTONIC_RAW);
            crossings=function(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());
            const auto wall_end=clock_ns(CLOCK_MONOTONIC_RAW),cpu_end=clock_ns(CLOCK_PROCESS_CPUTIME_ID),utc_end=clock_ns(CLOCK_REALTIME);
            const auto after=kkt_rusage_observer::read(observer.pid);const bool valid=observer.valid_pair(before,after);
            if(!valid) { observer.print_pair(std::cerr,before,after,false);std::cerr<<'\n'; }
            require(valid && wall_end>wall_start && cpu_end>cpu_start && utc_end>=utc_start,"counter/clock failure");
            observer.previous=after;observer.have_previous=true;sink=crossings;replay.validate(stride,crossings);
            const auto actual_degree_hash=int_fingerprint(replay.degree);require(actual_degree_hash==degree_hash,"degree checksum");
            require(reinterpret_cast<std::uintptr_t>(replay.edges.data())==edge_base && reinterpret_cast<std::uintptr_t>(replay.map.data())==map_base &&
                    reinterpret_cast<std::uintptr_t>(replay.degree.data())==degree_base,"allocation identity changed");
            std::cout<<"{\"schema\":\"contraction_address_call_v1\",\"position\":"<<position++<<",\"round\":"<<round<<",\"mode_position\":"<<slot
                     <<",\"mode\":\""<<(choice==0?"dense":"padded")<<"\",\"warmup\":"<<(round<0?"true":"false")<<",\"family\":\""<<family<<"\",\"n\":"<<n
                     <<",\"m\":"<<replay.edges.size()<<",\"graph_seed\":"<<seed<<",\"map_stride_ints\":"<<stride
                     <<",\"natural_edge_visits\":"<<replay.edges.size()<<",\"map_loads\":"<<2*replay.edges.size()<<",\"degree_updates\":"<<2*crossings
                     <<",\"crossing_edges\":"<<crossings<<",\"raw_components\":"<<trace.components<<",\"active_components\":"<<trace.active_components
                     <<",\"input_fingerprint\":"<<trace.input_fingerprint<<",\"component_fingerprint\":"<<component_hash<<",\"degree_fingerprint\":"<<actual_degree_hash
                     <<",\"edge_base\":"<<edge_base<<",\"map_base\":"<<map_base<<",\"degree_base\":"<<degree_base<<",\"kernel_address\":"<<reinterpret_cast<std::uintptr_t>(function)
                     <<",\"map_backing_bytes\":"<<16*n*sizeof(int)<<",\"map_payload_bytes\":"<<n*sizeof(int)<<",\"map_address_span_bytes\":"<<(stride*(n-1)+1)*sizeof(int)
                     <<",\"wall_clock\":\"CLOCK_MONOTONIC_RAW\",\"wall_ns\":"<<wall_end-wall_start<<",\"cpu_ns\":"<<cpu_end-cpu_start
                     <<",\"utc_start_ns\":"<<utc_start<<",\"utc_end_ns\":"<<utc_end<<",\"rusage\":";
            observer.print_pair(std::cout,before,after,true);std::cout<<",\"oracle\":\"pass\",\"validation\":\"pass\"}\n"<<std::flush;
        }
        require(position==10,"row count");return 0;
    }catch(const std::exception& e) { std::cerr<<"contraction_address_replay: "<<e.what()<<'\n';return 1; }
}
