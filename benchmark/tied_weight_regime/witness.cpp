// Untimed work witness. Raw ties are an explicitly unsupported KKT diagnostic.
#include "kkt/kkt.hpp"
#include "kkt/experimental_weight_ranks.hpp"
#include "kkt/experimental_multigraph_contraction.hpp"
#include "common/work_stats.hpp"
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>
#ifndef WITNESS_CONFIG
#define WITNESS_CONFIG "unknown"
#endif
struct DSU {
    std::vector<int> p;
    explicit DSU(int n):p(n,-1){}
    int root(int x) { while(p[x]>=0) { if(p[p[x]]>=0)p[x]=p[p[x]];x=p[x]; } return x; }
    bool join(int a,int b) { a=root(a);b=root(b);if(a==b)return false;
        if(p[a]>p[b])std::swap(a,b);p[a]+=p[b];p[b]=a;return true; }
};
void require(bool condition,const char* what) { if(!condition)throw std::runtime_error(what); }
std::vector<int> oracle(const problem& input) {
    std::vector<int> positions(input.graph_edges.size());
    std::iota(positions.begin(),positions.end(),0);
    std::sort(positions.begin(),positions.end(),[&](int a,int b) {
        if(input.graph_edges[a].cost!=input.graph_edges[b].cost)
            return input.graph_edges[a].cost<input.graph_edges[b].cost;
        return a<b;
    });
    DSU d(input.num_vertices);std::vector<int> ids;
    for(int pos:positions) {const auto&e=input.graph_edges[pos];if(d.join(e.from,e.to))ids.push_back(e.id);}
    std::sort(ids.begin(),ids.end());return ids;
}
void check_ranking(const problem& input,const problem& ranked,const kkt_experiment::weight_rank_work& work) {
    require(input.num_vertices==ranked.num_vertices && input.max_edge_id==ranked.max_edge_id,"metadata changed");
    require(input.graph_edges.size()==ranked.graph_edges.size(),"edge count changed");
    std::vector<int> positions(input.graph_edges.size());std::iota(positions.begin(),positions.end(),0);
    std::sort(positions.begin(),positions.end(),[&](int a,int b) {
        const auto&x=input.graph_edges[a];const auto&y=input.graph_edges[b];
        return x.cost!=y.cost?x.cost<y.cost:a<b;
    });
    for(std::size_t rank=0;rank<positions.size();++rank) {
        const int pos=positions[rank];const auto&a=input.graph_edges[pos];const auto&b=ranked.graph_edges[pos];
        require(a.from==b.from&&a.to==b.to&&a.id==b.id,"ranker changed graph identity/order");
        require(b.cost==static_cast<int>(rank),"ranker differs from independent total order");
    }
    const std::size_t m=input.graph_edges.size();
    require(work.copied_edges==m&&work.rank_writes==m,"copy/rank accounting mismatch");
    require(work.radix_passes==(m?4:0)&&work.histogram_edge_visits==4*m&&work.scatter_edge_visits==4*m,"radix accounting mismatch");
    require(work.index_initializations==3*m&&work.histogram_slots==(m?1024:0)&&work.prefix_slots==(m?1024:0),"array accounting mismatch");
}
void check_solver(const problem& original,const std::unordered_set<int>& ids,bool canonical) {
    auto expected=oracle(original);DSU forest(original.num_vertices);
    std::vector<std::pair<int,int>> lookup;lookup.reserve(original.graph_edges.size());
    for(std::size_t i=0;i<original.graph_edges.size();++i) {
        const auto&e=original.graph_edges[i];lookup.emplace_back(e.id,static_cast<int>(i));
    }
    std::sort(lookup.begin(),lookup.end());
    long long cost=0,expected_cost=0;
    for(int id:ids) {
        const auto it=std::lower_bound(lookup.begin(),lookup.end(),std::make_pair(id,-1));
        require(it!=lookup.end()&&it->first==id,"unknown ID");const auto&e=original.graph_edges[it->second];
        require(forest.join(e.from,e.to),"result cycle");cost+=e.cost;
    }
    for(int id:expected) {
        const auto it=std::lower_bound(lookup.begin(),lookup.end(),std::make_pair(id,-1));
        expected_cost+=original.graph_edges[it->second].cost;
    }
    require(ids.size()==expected.size()&&cost==expected_cost,"wrong MSF cardinality/cost");
    // Every input edge's endpoints must be connected in the returned forest.
    for(const auto&e:original.graph_edges)require(forest.root(e.from)==forest.root(e.to),"forest does not span input component");
    if(canonical) {std::vector<int> actual(ids.begin(),ids.end());std::sort(actual.begin(),actual.end());require(actual==expected,"canonical MSF IDs differ");}
}
problem fixture(int n,bool ties) {
    require(n>=256 && n<=std::numeric_limits<int>::max()/9,"fixture size outside range");
    for(int value=n;value>1;value/=4)require(value%4==0,"fixture requires power of four");
    std::vector<int> cuts(n-1);std::iota(cuts.begin(),cuts.end(),1);
    std::stable_sort(cuts.begin(),cuts.end(),[](int a,int b){return __builtin_ctz(unsigned(a))<__builtin_ctz(unsigned(b));});
    std::vector<Edge> edges;
    for(int cut:cuts) {const int id=static_cast<int>(edges.size());edges.emplace_back(cut-1,cut,ties?1:id+1,id);}
    const int half=n/2;
    for(int offset=0;static_cast<int>(edges.size())<9*n-1;++offset)
        for(int a=0;a<half&&static_cast<int>(edges.size())<9*n-1;++a) {
            const int b=half+(a+offset)%half;
            if(a==half-1&&b==half)continue; // Already a path edge.
            const int id=static_cast<int>(edges.size());edges.emplace_back(a,b,ties?1:id+1,id);
        }
    return problem(n,std::move(edges));
}
std::uint64_t check_spine(const problem& original) {
    problem current=original;std::uint64_t total=0;const int n=original.num_vertices;
    while(!current.graph_edges.empty()) {
        total+=current.graph_edges.size();const int before=current.num_vertices;
        const auto next=kkt_experiment::retain_parallel_two_steps_compose_quotient_map(current);
        if(before>4) {
            require(next.reduced.num_vertices==before/4,"spine did not quarter vertices");
            require(next.reduced.graph_edges.size()==static_cast<std::size_t>(8*n+before/4-1),"spine lost a cross-half chord");
        } else require(next.reduced.graph_edges.empty(),"final spine contraction not empty");
        current=next.reduced;
    }
    std::uint64_t exact=0;for(int vertices=n;vertices>1;vertices/=4)exact+=8ULL*n+vertices-1;
    require(total==exact,"spine count formula mismatch");return total;
}
void print_work(const kkt_experiment::weight_rank_work&w) {
    std::cout<<"\"rank_passes\":"<<w.radix_passes<<",\"rank_histogram_visits\":"<<w.histogram_edge_visits
      <<",\"rank_scatter_visits\":"<<w.scatter_edge_visits<<",\"rank_histogram_slots\":"<<w.histogram_slots
      <<",\"rank_prefix_slots\":"<<w.prefix_slots<<",\"rank_index_initializations\":"<<w.index_initializations
      <<",\"rank_copied_edges\":"<<w.copied_edges<<",\"rank_writes\":"<<w.rank_writes;
}
void run(int n,const std::string&arm,unsigned seed) {
    const bool ties=arm!="distinct";const auto original=fixture(n,ties);problem input=original;
    kkt_experiment::weight_rank_work preprocessing;
    if(arm=="ranked_ties") {input=kkt_experiment::with_stable_weight_ranks(original,&preprocessing);check_ranking(original,input,preprocessing);}
    kkt_work::WorkStats s;std::unordered_set<int> ids;
    {kkt_work::ScopedWorkStats scope(s);ids=kkt(input,seed);}
    check_solver(original,ids,arm!="ties");
    std::uint64_t spine=0;
    if(arm=="ties") {
        spine=check_spine(original);
#ifdef KKT_EXPERIMENT_FUSE_TWO_CONTRACTIONS
        require(s.verifier_edges==s.filtered_edges,"raw ties unexpectedly pruned");
        require(s.kkt_edges>=spine,"full solver volume below continuation spine");
#endif
    }
    std::cout<<"{\"config\":\""<<WITNESS_CONFIG<<"\",\"arm\":\""<<arm<<"\",\"n\":"<<n<<",\"m\":"<<original.graph_edges.size()
      <<",\"seed\":"<<seed<<",\"root_after_two_vertices\":"<<s.root_after_two_vertices<<",\"root_after_two_edges\":"<<s.root_after_two_edges<<",\"kkt_edges\":"<<s.kkt_edges<<",\"contraction_edges\":"<<s.contraction_edges
      <<",\"contraction_edge_visits\":"<<s.contraction_edge_visits<<",\"verifier_edges\":"<<s.verifier_edges
      <<",\"filtered_edges\":"<<s.filtered_edges<<",\"sampled_edges\":"<<s.sampled_edges
      <<",\"sampling_edge_visits\":"<<s.sampling_edge_visits<<",\"calls\":"<<s.kkt_calls<<",\"depth\":"<<s.max_depth
      <<",\"retained_spine_edge_volume\":"<<spine<<",";print_work(preprocessing);std::cout<<",\"oracle\":\"pass\"}\n";
}
void self_test() {
    std::vector<problem> fixtures;
    fixtures.emplace_back(0,std::vector<Edge>{});fixtures.emplace_back(7,std::vector<Edge>{});
    fixtures.emplace_back(9,std::vector<Edge>{{0,1,INT32_MIN,INT32_MIN},{0,1,INT32_MIN,INT32_MAX},{1,2,-1,-7},{2,3,0,1000003},{0,3,INT32_MAX,0},{4,5,7,-100},{5,6,7,8123},{4,6,7,901}});
    std::mt19937 rng(991713);
    for(int trial=0;trial<40;++trial) {
        const int n=5+trial;std::vector<Edge> edges;
        for(int i=0;i<4*n;++i) {
            const int active=n-2;int a=int(rng()%active),b=int(rng()%(active-1));if(b>=a)++b;
            const int choices[]={INT32_MIN,-17,-1,0,0,1,1,7,INT32_MAX};
            edges.emplace_back(a,b,choices[rng()%9],i%2?INT32_MAX-i*1009:INT32_MIN+i*1009);
        }
        fixtures.emplace_back(n,std::move(edges),INT64_MAX);
    }
    int calls=0;
    for(const auto& original:fixtures) {
        const auto snapshot=original.graph_edges;
        kkt_experiment::weight_rank_work w;auto ranked=kkt_experiment::with_stable_weight_ranks(original,&w);
        check_ranking(original,ranked,w);require(original.graph_edges==snapshot,"ranker mutated source");
        for(unsigned seed:{0u,42u,607u}) {const auto ranked_snapshot=ranked.graph_edges;check_solver(original,kkt(ranked,seed),true);require(ranked.graph_edges==ranked_snapshot,"solver mutated ranked input");++calls;}
    }
    std::cout<<"{\"self_test\":\"pass\",\"fixtures\":"<<fixtures.size()<<",\"solver_calls\":"<<calls<<"}\n";
}
int main(int argc,char**argv) {
    try {if(argc==2&&std::string(argv[1])=="--self-test")self_test();
        else for(int n:{256,1024,4096,16384,65536})for(unsigned seed:{0u,42u,607u})for(const std::string arm:{"distinct","ties","ranked_ties"})run(n,arm,seed);
    }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
}
