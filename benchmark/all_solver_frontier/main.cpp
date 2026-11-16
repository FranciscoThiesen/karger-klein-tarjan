// Common tuple input; native vector outputs. See PROTOCOL.md for timing scope.
#include "../../kkt/kkt.hpp"
#include "../../kruskal/kruskal.hpp"
#include "../../prim/prim.hpp"
#include "../../boruvka/boruvka.hpp"
#include "../core_attachment_fixtures.hpp"
#include "../mst_certificate.hpp"
#include "../prefix_rusage/preparation/rusage_observer.hpp"
#include "modern_boruvka.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <ctime>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

std::pair<std::vector<int>, problem> boruvka_step(const problem&);
namespace {
using Graph = benchmark_validation::Graph;
constexpr std::array<const char*,8> names = {"kkt","kruskal","prim","boruvka",
    "compacting_boruvka","retained_packed","retained_composed","retained_fused"};
void require(bool ok, const std::string& message) { if (!ok) throw std::runtime_error(message); }
std::uint64_t clock_ns(clockid_t which) {
    timespec t{}; require(clock_gettime(which,&t)==0 && t.tv_sec>=0 && t.tv_nsec>=0 &&
        t.tv_nsec<1000000000,"clock failed");
    return std::uint64_t(t.tv_sec)*1000000000+std::uint64_t(t.tv_nsec);
}
std::uint64_t continuous_ns() {
    static const auto scale=[] { mach_timebase_info_data_t s{};
        require(mach_timebase_info(&s)==KERN_SUCCESS && s.numer && s.denom,"timebase"); return s; }();
    return static_cast<std::uint64_t>(static_cast<__uint128_t>(mach_continuous_time())*scale.numer/scale.denom);
}
std::uint64_t fingerprint(const Graph& graph, int n) {
    std::uint64_t h=UINT64_C(14695981039346656037);
    const auto add=[&](int x) { h^=static_cast<std::uint32_t>(x); h*=UINT64_C(1099511628211); };
    add(n); for(const auto& [u,v,w,id]:graph) { add(u); add(v); add(w); add(id); } return h;
}
std::uint64_t fingerprint(const std::vector<int>& ids) {
    std::uint64_t h=UINT64_C(14695981039346656037);
    for(int id:ids) { h^=static_cast<std::uint32_t>(id); h*=UINT64_C(1099511628211); } return h;
}
Graph oracle(const Graph& graph,int n) {
    std::vector<std::size_t> order(graph.size()); std::iota(order.begin(),order.end(),0);
    std::sort(order.begin(),order.end(),[&](auto a,auto b){return std::get<2>(graph[a])<std::get<2>(graph[b]);});
    benchmark_validation::detail::DisjointSet d(n); Graph out;
    for(auto i:order) if(d.unite(std::get<0>(graph[i]),std::get<1>(graph[i]))) out.push_back(graph[i]);
    return out;
}
std::vector<int> sorted_ids(const Graph& graph) {
    std::vector<int> ids; for(const auto& e:graph) ids.push_back(std::get<3>(e));
    std::sort(ids.begin(),ids.end()); return ids;
}
std::vector<int> compact(problem input) {
    std::vector<int> ids;
    while(!input.graph_edges.empty()) {
        auto r=boruvka_step(input); ids.insert(ids.end(),r.first.begin(),r.first.end()); input=std::move(r.second);
    } return ids;
}
std::vector<int> run_ids(int a,const Graph& graph,int n,unsigned seed) {
    if(a==0) { problem p(n,graph); return kkt_edge_ids(p,seed); }
    if(a==4) return compact(problem(n,graph));
    const auto kind=a==5?benchmark_frontier::RetainedKernel::packed:
        a==6?benchmark_frontier::RetainedKernel::composed:benchmark_frontier::RetainedKernel::fused;
    return benchmark_frontier::modern_boruvka(problem(n,graph),kind);
}
Graph run_tuples(int a,const Graph& graph,int n) {
    if(a==1) return kruskal(graph,n); if(a==2) return prim(graph,n); return boruvka(graph,n);
}
bool correct(std::vector<int> ids,const std::vector<int>& expected,const std::vector<const Graph::value_type*>&) {
    std::sort(ids.begin(),ids.end()); return ids==expected;
}
bool correct(const Graph& result,const std::vector<int>& expected,const std::vector<const Graph::value_type*>& by_id) {
    if(sorted_ids(result)!=expected) return false;
    for(const auto& [u,v,w,id]:result) {
        if(id<0 || static_cast<std::size_t>(id)>=by_id.size() || !by_id[id]) return false;
        const auto [a,b,c,j]=*by_id[id]; (void)j;
        if(w!=c || !((u==a&&v==b)||(u==b&&v==a))) return false;
    } return true;
}
struct Measurement {
    std::uint64_t wall0,wall1,cpu0,cpu1,cont0,cont1,utc0,utc1;
    kkt_rusage_observer::Snapshot before{},after{};
    bool clocks=false,counters=false,oracle=false;
};
template<class F> Measurement measure(F&& f,kkt_rusage_observer::Observer& obs,bool observed,
    const std::vector<int>& expected,const std::vector<const Graph::value_type*>& by_id) {
    Measurement m{}; (void)continuous_ns(); m.utc0=clock_ns(CLOCK_REALTIME);
    if(observed) m.before=kkt_rusage_observer::read(obs.pid);
    m.cont0=continuous_ns(); m.wall0=clock_ns(CLOCK_MONOTONIC_RAW); m.cpu0=clock_ns(CLOCK_PROCESS_CPUTIME_ID);
    const auto result=f();
    m.cpu1=clock_ns(CLOCK_PROCESS_CPUTIME_ID); m.wall1=clock_ns(CLOCK_MONOTONIC_RAW); m.cont1=continuous_ns();
    if(observed) m.after=kkt_rusage_observer::read(obs.pid);
    m.utc1=clock_ns(CLOCK_REALTIME);
    const auto wall=m.wall1-m.wall0,cont=m.cont1-m.cont0,gap=wall>cont?wall-cont:cont-wall;
    m.clocks=m.wall1>m.wall0 && m.cpu1>m.cpu0 && m.cont1>=m.cont0 && gap<10000000+wall/100;
    m.counters=!observed || (obs.valid_pair(m.before,m.after) &&
        m.before.after_ns<=m.wall0 && m.wall1<=m.after.before_ns);
    if(observed) { obs.previous=m.after; obs.have_previous=true; }
    // Validation and returned output destruction are outside both timers.
    m.oracle=correct(result,expected,by_id); return m;
}
struct Options {
    std::string family="leaf_distance4",campaign="discovery1",build_id="unset",mode="plain";
    int n=65536,density=16,reps=8,warmups=1; unsigned graph_seed=35000011,solver_seed=350003;
    bool reverse=false;
};
unsigned number(const std::string& s) {
    require(!s.empty()&&s.find_first_not_of("0123456789")==std::string::npos,"invalid integer");
    auto x=std::stoull(s); require(x<=UINT32_MAX,"integer overflow"); return unsigned(x);
}
bool safe_token(const std::string& s) {
    return !s.empty()&&s.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-. ")==std::string::npos;
}
Options parse(int argc,char** argv) {
    Options o; std::vector<std::string> seen;
    for(int i=1;i<argc;++i) {
        std::string key=argv[i]; require(std::find(seen.begin(),seen.end(),key)==seen.end(),"duplicate option"); seen.push_back(key);
        require(++i<argc,"missing value"); std::string v=argv[i];
        if(key=="--family") o.family=v; else if(key=="--campaign") o.campaign=v;
        else if(key=="--build-id") o.build_id=v; else if(key=="--mode") o.mode=v;
        else if(key=="--graph-seed") o.graph_seed=number(v); else if(key=="--solver-seed") o.solver_seed=number(v);
        else if(key=="--n") { require(number(v)<=4194304,"n too large"); o.n=int(number(v)); }
        else if(key=="--density") { require(number(v)<=512,"density too large"); o.density=int(number(v)); }
        else if(key=="--repetitions") { require(number(v)<=64,"too many repetitions"); o.reps=int(number(v)); }
        else if(key=="--warmups") { require(number(v)<=8,"too many warmups"); o.warmups=int(number(v)); }
        else if(key=="--reverse") { require(v=="0"||v=="1","bad reverse"); o.reverse=v=="1"; }
        else throw std::runtime_error("unknown option: "+key);
    }
    require(safe_token(o.campaign)&&safe_token(o.build_id),"unsafe token");
    require(o.mode=="plain"||o.mode=="observed","bad mode");
    require(benchmark_attachments::known(o.family),"bad family");
    benchmark_attachments::edge_count({o.family,o.n,o.density,0});
    require(o.reps>=8&&o.reps%8==0&&o.warmups>=1,"use full eight-position rotations and a warmup");
    return o;
}
void identity(const Options& o,std::size_t m,std::uint64_t gf,std::uint64_t mf) {
    std::cout<<"\"campaign\":\""<<o.campaign<<"\",\"build_id\":\""<<o.build_id
      <<"\",\"config_id\":\"current8-native-output-v1\",\"family\":\""<<o.family
      <<"\",\"mode\":\""<<o.mode<<"\",\"n\":"<<o.n<<",\"m\":"<<m<<",\"density\":"<<o.density
      <<",\"graph_seed\":"<<o.graph_seed<<",\"solver_seed\":"<<o.solver_seed
      <<",\"graph_fingerprint\":\""<<gf<<"\",\"mst_fingerprint\":\""<<mf<<'"';
}
void run(const Options& o) {
    const auto graph=benchmark_attachments::make_fixture({o.family,o.n,o.density,0},o.graph_seed).graph;
    const auto snapshot=graph;
    const auto tree=oracle(graph,o.n); benchmark_validation::certify_mst(graph,tree,o.n);
    const auto expected=sorted_ids(tree);
    std::vector<const Graph::value_type*> by_id(graph.size(),nullptr);
    for(const auto& e:graph) by_id[std::get<3>(e)]=&e;
    const auto gf=fingerprint(graph,o.n),mf=fingerprint(expected);
    std::array<int,8> order; std::iota(order.begin(),order.end(),0);
    std::mt19937 rng(o.graph_seed^o.solver_seed); std::shuffle(order.begin(),order.end(),rng);
    if(o.reverse) std::reverse(order.begin(),order.end());
    kkt_rusage_observer::Observer obs;
    for(int round=-o.warmups;round<o.reps;++round) {
        const bool warm=round<0; const int rep=warm?round+o.warmups:round;
        for(int pos=0;pos<8;++pos) {
            const int a=order[(pos+rep)%8];
            const auto m=(a>=1&&a<=3)?measure([&]{return run_tuples(a,graph,o.n);},obs,o.mode=="observed",expected,by_id):
                measure([&]{return run_ids(a,graph,o.n,o.solver_seed);},obs,o.mode=="observed",expected,by_id);
            const bool unchanged=graph==snapshot;
            std::cout<<"{\"type\":\"measurement\","; identity(o,graph.size(),gf,mf);
            std::cout<<",\"algorithm\":\""<<names[a]<<"\",\"warmup\":"<<warm<<",\"rep\":"<<rep<<",\"order\":"<<pos
              <<",\"wall_ns\":"<<m.wall1-m.wall0<<",\"cpu_ns\":"<<m.cpu1-m.cpu0
              <<",\"wall_before_ns\":"<<m.wall0<<",\"wall_after_ns\":"<<m.wall1
              <<",\"cpu_before_ns\":"<<m.cpu0<<",\"cpu_after_ns\":"<<m.cpu1
              <<",\"continuous_before_ns\":"<<m.cont0<<",\"continuous_after_ns\":"<<m.cont1
              <<",\"utc_before_ns\":"<<m.utc0<<",\"utc_after_ns\":"<<m.utc1
              <<",\"oracle\":"<<m.oracle<<",\"input_unchanged\":"<<unchanged
              <<",\"clock_guard\":"<<m.clocks<<",\"counter_guard\":"<<m.counters<<",\"instructions\":";
            if(o.mode=="observed") std::cout<<m.after.value[2]-m.before.value[2]; else std::cout<<"null";
            std::cout<<",\"cycles\":"; if(o.mode=="observed") std::cout<<m.after.value[3]-m.before.value[3]; else std::cout<<"null";
            std::cout<<",\"observation\":"; if(o.mode=="observed") obs.print_pair(std::cout,m.before,m.after,m.counters); else std::cout<<"null";
            std::cout<<"}\n"<<std::flush;
            require(m.oracle&&unchanged&&m.clocks&&m.counters,"measurement/correctness guard failed; row retained");
        }
    }
    std::cout<<"{\"type\":\"case_complete\","; identity(o,graph.size(),gf,mf);
    std::cout<<",\"repetitions\":"<<o.reps<<",\"warmups\":"<<o.warmups<<",\"algorithms\":8}\n";
}
void selftest() {
    int checks=0;
    for(unsigned seed:{17u,83u,1907u}) for(const auto& family:benchmark_attachments::families) {
        // n=256,density=1 fits all attachment block sizes.
        const auto g=benchmark_attachments::make_fixture({family,256,1,0},seed).graph;
        const auto tree=oracle(g,256); benchmark_validation::certify_mst(g,tree,256);
        const auto ids=sorted_ids(tree); std::vector<const Graph::value_type*> by_id(g.size());
        for(const auto& e:g) by_id[std::get<3>(e)]=&e;
        const auto before=g;
        for(int a=0;a<8;++a) {
            const bool ok=(a>=1&&a<=3)?correct(run_tuples(a,g,256),ids,by_id):correct(run_ids(a,g,256,seed),ids,by_id);
            require(ok&&g==before,"connected fixture differential failed"); ++checks;
        }
    }
    // Contracting controls additionally support forests, parallel edges, sparse
    // signed IDs, isolates, signed distinct weights, and empty edge vectors.
    const std::vector<Graph> forests={ {}, {{0,1,-4,-7}},
        {{0,1,-9,-7},{0,1,5,2000000000},{1,2,4,-100},{3,4,2,99}},
        {{0,1,4,9},{1,2,-2,11},{2,3,8,17},{0,3,6,-1},{4,5,1,19}} };
    for(const auto& g:forests) {
        const auto expected=sorted_ids(oracle(g,8)); const auto before=g;
        for(int a:{0,4,5,6,7}) { auto got=run_ids(a,g,8,17); std::sort(got.begin(),got.end());
            require(got==expected&&g==before,"forest/sparse ID differential failed"); ++checks; }
    }
    std::cout<<"{\"type\":\"selftest\",\"checks\":"<<checks<<",\"pass\":true}\n";
}
}
int main(int argc,char** argv) {
    std::cout<<std::boolalpha;
    try { if(argc==2&&std::string(argv[1])=="--selftest") selftest(); else run(parse(argc,argv)); }
    catch(const std::exception& e) { std::cerr<<e.what()<<'\n'; std::cout<<"{\"type\":\"error\",\"message\":\"run failed; see stderr\"}\n"; return 1; }
}
