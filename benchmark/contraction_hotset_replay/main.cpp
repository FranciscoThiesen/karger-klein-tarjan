#include "replay.hpp"
#include "../memory_calibration/rusage_observer.hpp"
#include <charconv>
#include <cstring>
#include <iostream>
#include <string>
#include <sys/sysctl.h>
#include <sys/utsname.h>

namespace {
using contraction_replay::Trace;
using contraction_replay::fixture;
using contraction_replay::int_fingerprint;
using namespace contraction_hotset;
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
std::size_t granules(std::uintptr_t base,std::size_t bytes,std::size_t unit) {
    return bytes?1+(base%unit+bytes-1)/unit:0;
}
void self_test() {
    std::vector<problem> inputs;
    inputs.emplace_back(0,std::vector<Edge>{});inputs.emplace_back(1,std::vector<Edge>{});
    inputs.emplace_back(2,std::vector<Edge>{{0,1,1,0}});
    inputs.emplace_back(6,std::vector<Edge>{{0,1,1,0},{2,3,2,1}});
    inputs.emplace_back(8,std::vector<Edge>{{0,1,1,0},{2,3,2,1},{4,5,3,2},{6,7,4,3},{1,2,10,4},{3,4,11,5},{5,6,12,6},{0,7,13,7},{1,2,14,8}});
    inputs.emplace_back(7,std::vector<Edge>{{0,0,-5,0},{1,2,-4,1},{3,4,-3,2},{2,3,5,3},{0,1,6,4},{4,5,7,5}});
    for(const auto& family:{"leaf_hierarchy4","leaf_shuffled4","gnm_random"})for(unsigned seed:{19000013u,19000043u})inputs.push_back(fixture(family,1024,seed));
    for(int m:{2,3,7,8,9,15,16,17,31,32,33}) {
        std::vector<Edge> edges{{0,1,-2,0},{2,3,-1,1}};
        for(int i=2;i<m;++i)edges.emplace_back(i%2?1:0,i%3?2:3,i,i);
        inputs.emplace_back(5,std::move(edges));
    }
    std::size_t cases=0,calls=0,terminal=0;
    for(auto& p:inputs) {
        Trace trace(std::move(p));++cases;
        if(!trace.eligible()) { ++terminal;continue; }
        Replay replay(trace);const auto edge_base=replay.edges.data();const auto map_base=replay.map.data(),degree_base=replay.degree.data();
        for(const auto& spec:specs)for(bool packed:{false,true,true,false}) {
            replay.prepare(packed,spec.decoded);
            const auto got=spec.function(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());
            replay.validate(packed,spec,got);require(edge_base==replay.edges.data() && map_base==replay.map.data() && degree_base==replay.degree.data(),"replay allocation moved");++calls;
            const auto f=replay.footprint(packed,128,16384);
            require(f.lines*128>=replay.hot.size()*sizeof(int) && f.pages*16384>=replay.hot.size()*sizeof(int),"footprint capacity");
        }
    }
    for(const auto& spec:specs) { require(spec.function(nullptr,0,nullptr,nullptr)==0,"zero-edge kernel");++calls; }
    Trace trace(problem(4,std::vector<Edge>{{0,1,1,0},{2,3,2,1},{1,2,5,2}}));Replay replay(trace);replay.prepare(false,false);
    const auto got=specs[0].function(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());++calls;replay.validate(false,specs[0],got);
    ++replay.degree[0];negative([&]{replay.validate(false,specs[0],got);});--replay.degree[0];
    negative([&]{replay.validate(false,specs[0],got+1);});
    ++replay.map[0];negative([&]{replay.validate(false,specs[0],got);});--replay.map[0];
    ++replay.edges[0].cost;negative([&]{replay.validate(false,specs[0],got);});--replay.edges[0].cost;
    ++replay.edges[0].from;negative([&]{replay.validate(false,specs[0],got);});--replay.edges[0].from;
    const int saved=replay.physical_of[0];replay.physical_of[0]=replay.physical_of[1];negative([&]{replay.prepare(true,false);});replay.physical_of[0]=saved;
    negative([]{Trace invalid(problem(2,std::vector<Edge>{{0,1,1,0},{0,1,2,0}}));});
    negative([]{Trace invalid(problem(2,std::vector<Edge>{{0,2,1,0}}));});
    replay.prepare(true,true);replay.validate(true,specs[1],replay.expected_checksum);++replay.edges[0].from;
    negative([&]{replay.validate(true,specs[1],replay.expected_checksum);});
    replay.prepare(false,false);++replay.edges[0].id;negative([&]{replay.validate(false,specs[0],replay.expected_checksum);});
    // Directly inspect a real leaf fixture's hot set and packed-map permutation.
    Trace leaf(fixture("leaf_hierarchy4",1024,19000013));Replay hot(leaf);
    require(hot.hot.size()==256 && hot.hot_loads==253*UINT64_C(1024)/4,"leaf hot-set incidence");
    for(std::size_t p=0;p<hot.hot.size();++p)require(hot.incidence[hot.logical_at[p]]>1,"packed hot prefix");
    require(cases==23 && terminal==3 && calls==163,"self-test count");
    std::cout<<"PASS contraction_hotset_replay cases=23 terminal_cases=3 kernel_calls=163 negative_cases=10 hotset_case=1\n";
}
}
int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string(argv[1])=="--self-test") { self_test();return 0; }
        require(argc==5,"usage: contraction_hotset_replay --n N --seed S | --self-test");
        std::uint64_t n=0,seed=0;bool have_n=false,have_seed=false;
        for(int i=1;i<argc;i+=2) {
            const std::string flag(argv[i]);
            if(flag=="--n") { require(!have_n,"duplicate n");n=number(argv[i+1]);have_n=true; }
            else if(flag=="--seed") { require(!have_seed,"duplicate seed");seed=number(argv[i+1]);have_seed=true; }
            else require(false,"unknown flag");
        }
        require(have_n && have_seed && n>=16384 && n<=1048576 && (n&(n-1))==0 &&
                (seed==19000013 || seed==19000043),"fixed fixture matrix required");
        const Geometry geometry;Trace trace(fixture("leaf_hierarchy4",static_cast<int>(n),static_cast<unsigned>(seed)));
        require(trace.eligible(),"ineligible: production returns before the degree pass");Replay replay(trace);
        require(replay.hot.size()==n/4 && replay.hot_loads==253*n/4 && replay.edges.size()==32*n,"leaf hot-set cardinality/incidence");
        const auto edge_base=reinterpret_cast<std::uintptr_t>(replay.edges.data()),map_base=reinterpret_cast<std::uintptr_t>(replay.map.data()),degree_base=reinterpret_cast<std::uintptr_t>(replay.degree.data());
        const auto component_hash=int_fingerprint(trace.component),degree_hash=int_fingerprint(trace.expected_degree);
        const auto original_footprint=replay.footprint(false,geometry.line,geometry.page),packed_footprint=replay.footprint(true,geometry.line,geometry.page);
        kkt_rusage_observer::Observer observer;
        std::cout<<"{\"schema\":\"contraction_hotset_metadata_v1\",\"trace_scope\":\"root_first_contraction\",\"setup_state\":\"physical_order_map_write_then_edge_encode_then_degree_zero\",\"family\":\"leaf_hierarchy4\",\"n\":"<<n<<",\"m\":"<<replay.edges.size()<<",\"graph_seed\":"<<seed
                 <<",\"input_fingerprint\":"<<trace.input_fingerprint<<",\"topology_fingerprint\":"<<trace.topology_fingerprint
                 <<",\"raw_components\":"<<trace.components<<",\"active_components\":"<<trace.active_components<<",\"crossing_edges\":"<<trace.crossings
                 <<",\"selected_count\":"<<trace.selected_count<<",\"selected_fingerprint\":"<<trace.selected_fingerprint<<",\"quotient_fingerprint\":"<<trace.quotient_fingerprint
                 <<",\"component_fingerprint\":"<<component_hash<<",\"degree_fingerprint\":"<<degree_hash<<",\"physical_permutation_fingerprint\":"<<int_fingerprint(replay.physical_of)
                 <<",\"max_edge_id\":"<<trace.original.max_edge_id<<",\"map_checksum\":"<<replay.expected_checksum
                 <<",\"component_from_sum\":"<<replay.from_sum<<",\"component_to_sum\":"<<replay.to_sum
                 <<",\"hot_vertices\":"<<replay.hot.size()<<",\"hot_map_loads\":"<<replay.hot_loads<<",\"total_map_loads\":"<<2*replay.edges.size()
                 <<",\"edge_base\":"<<edge_base<<",\"map_base\":"<<map_base<<",\"degree_base\":"<<degree_base<<",\"map_backing_bytes\":"<<n*sizeof(int)
                 <<",\"rows\":20,\"rounds\":4,\"kernel_addresses\":{";
        for(int k=0;k<2;++k) { if(k)std::cout<<',';std::cout<<'"'<<specs[k].name<<"\":"<<reinterpret_cast<std::uintptr_t>(specs[k].function); }
        std::cout<<"},\"production_quotient_oracle\":\"pass\",\"geometry\":";geometry.print(std::cout);std::cout<<",\"validation\":\"pass\"}\n"<<std::flush;
        std::size_t position=0;
        for(int round=-1;round<4;++round)for(int kernel_slot=0;kernel_slot<2;++kernel_slot) {
            const int kernel_swap=(round==1 || round==2)?1:0;
            const int k=round<0?kernel_slot:(kernel_slot+kernel_swap)%2;const auto& spec=specs[k];
            for(int slot=0;slot<2;++slot) {
                const int choice=round<0?slot:(slot+round%2)%2;const bool packed=choice!=0;
                replay.prepare(packed,spec.decoded);const auto function=spec.function;
                const auto before=kkt_rusage_observer::read(observer.pid);
                const auto utc_start=clock_ns(CLOCK_REALTIME),cpu_start=clock_ns(CLOCK_PROCESS_CPUTIME_ID),wall_start=clock_ns(CLOCK_MONOTONIC_RAW);
                const auto got=function(replay.edges.data(),replay.edges.size(),replay.map.data(),replay.degree.data());
                const auto wall_end=clock_ns(CLOCK_MONOTONIC_RAW),cpu_end=clock_ns(CLOCK_PROCESS_CPUTIME_ID),utc_end=clock_ns(CLOCK_REALTIME);
                const auto after=kkt_rusage_observer::read(observer.pid);const bool valid=observer.valid_pair(before,after);
                if(!valid) { observer.print_pair(std::cerr,before,after,false);std::cerr<<'\n'; }
                require(valid && wall_end>wall_start && cpu_end>cpu_start && utc_end>=utc_start,"counter/clock failure");
                observer.previous=after;observer.have_previous=true;sink=got;replay.validate(packed,spec,got);
                require(reinterpret_cast<std::uintptr_t>(replay.edges.data())==edge_base && reinterpret_cast<std::uintptr_t>(replay.map.data())==map_base &&
                        reinterpret_cast<std::uintptr_t>(replay.degree.data())==degree_base,"allocation identity changed");
                const auto& footprint=packed?packed_footprint:original_footprint;
                std::cout<<"{\"schema\":\"contraction_hotset_call_v1\",\"position\":"<<position++<<",\"round\":"<<round<<",\"kernel_position\":"<<kernel_slot<<",\"mode_position\":"<<slot
                         <<",\"kernel\":\""<<spec.name<<"\",\"mode\":\""<<(packed?"packed":"original")<<"\",\"decoded_semantic_control\":"<<(spec.decoded?"true":"false")
                         <<",\"warmup\":"<<(round<0?"true":"false")<<",\"family\":\"leaf_hierarchy4\",\"n\":"<<n<<",\"m\":"<<replay.edges.size()<<",\"graph_seed\":"<<seed
                         <<",\"natural_edge_visits\":"<<replay.edges.size()<<",\"map_loads\":"<<(spec.decoded?0:2*replay.edges.size())
                         <<",\"degree_updates\":0,\"crossing_tests\":0,\"checksum_accumulations\":"<<2*replay.edges.size()
                         <<",\"result\":"<<got<<",\"input_fingerprint\":"<<trace.input_fingerprint<<",\"component_fingerprint\":"<<component_hash
                         <<",\"edge_base\":"<<edge_base<<",\"map_base\":"<<map_base<<",\"degree_base\":"<<degree_base<<",\"kernel_address\":"<<reinterpret_cast<std::uintptr_t>(function)
                         <<",\"edge_stride_bytes\":"<<sizeof(Edge)<<",\"map_backing_bytes\":"<<n*sizeof(int)<<",\"map_payload_bytes\":"<<n*sizeof(int)
                         <<",\"map_span_lines\":"<<granules(map_base,n*sizeof(int),geometry.line)<<",\"map_span_pages\":"<<granules(map_base,n*sizeof(int),geometry.page)
                         <<",\"timed_map_reads_present\":"<<(spec.decoded?"false":"true")<<",\"hot_vertices\":"<<replay.hot.size()<<",\"hot_map_loads\":"<<replay.hot_loads
                         <<",\"hot_occupied_lines\":"<<footprint.lines<<",\"hot_occupied_pages\":"<<footprint.pages<<",\"hot_span_bytes\":"<<footprint.span
                         <<",\"hot_first_address\":"<<footprint.first<<",\"hot_last_address\":"<<footprint.last
                         <<",\"wall_clock\":\"CLOCK_MONOTONIC_RAW\",\"wall_ns\":"<<wall_end-wall_start<<",\"cpu_ns\":"<<cpu_end-cpu_start
                         <<",\"utc_start_ns\":"<<utc_start<<",\"utc_end_ns\":"<<utc_end<<",\"rusage\":";
                observer.print_pair(std::cout,before,after,true);std::cout<<",\"oracle\":\"pass\",\"validation\":\"pass\"}\n"<<std::flush;
            }
        }
        require(position==20,"row count");return 0;
    }catch(const std::exception& e) { std::cerr<<"contraction_hotset_replay: "<<e.what()<<'\n';return 1; }
}
