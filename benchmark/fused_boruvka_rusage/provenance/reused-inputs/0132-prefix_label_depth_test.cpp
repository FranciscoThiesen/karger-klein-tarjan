// Prepared source only; root owns native and sanitizer execution.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#include "before/benchmark/work_metrics.hpp"
#ifndef KKT_ENABLE_WORK_STATS
#error "Prefix-label focused oracle requires work counters"
#endif
#ifdef KKT_EXPERIMENT_PREFIX_LABEL_DEPTH
#error "The focused test selects its three distinct classes explicitly"
#endif
static_assert(benchmark_work::field_count == 65, "Review the work schema");
#define verifier_detail frozen_depth_reference
#include "before/verifier/experimental_depth_queries.hpp"
#undef verifier_detail
#undef KKT_EXPERIMENTAL_DEPTH_QUERIES_HPP
#include "after/verifier/experimental_depth_queries.hpp"
#include "after/verifier/experimental_prefix_label_depth.hpp"

namespace {
using Stats = kkt_work::WorkStats;
using Label = verifier_detail::prefix_depth_label;
namespace word = verifier_detail::prefix_label_detail;
std::uint64_t trees=0,queries=0,word_trees=0,fallback_trees=0,word_queries=0,fallback_queries=0;
std::uint64_t label_checks=0,width_checks=0,mask_checks=0,append_checks=0,scalar_queries=0;
std::uint64_t equal_code_distinct_pairs=0;
bool observed_lengths[66] = {};
int maximum_tree_depth=0;
void require(bool ok,const std::string& message) { if (!ok) throw std::runtime_error(message); }
unsigned oracle_width(std::uint64_t x) { unsigned n=0;while(x) {x/=2;++n;}return n; }
unsigned oracle_ceil(std::uint64_t x) { unsigned n=0;while(x>1) {x=x/2+x%2;++n;}return n; }
std::uint64_t oracle_mask(std::uint64_t difference) {
    std::uint64_t result=0;
    for (unsigned i=0;i<64;++i) {
        const auto bit=std::uint64_t(1)<<(63-i);
        if (difference&bit) break;
        result|=bit;
    }
    return result;
}
void width_case(std::uint64_t value) {
    require(word::bit_width(value)==oracle_width(value) && word::ceil_log2(value)==oracle_ceil(value),
            "independent unsigned width oracle");++width_checks;
}
void scalar_oracles() {
    const auto maximum=std::numeric_limits<std::uint64_t>::max();
    for (std::uint64_t value:{0ULL,1ULL,2ULL,0x7fffffffULL,0x80000000ULL,0xffffffffULL,
                             0x100000000ULL,0xfffffffffffffffeULL,0xffffffffffffffffULL}) width_case(value);
    for (unsigned bit=0;bit<64;++bit) {
        const auto power=std::uint64_t(1)<<bit;
        width_case(power);width_case(power-1);width_case(power+1);
        require(word::common_prefix_mask(power)==oracle_mask(power),"single difference bit mask");++mask_checks;
    }
    for (auto difference:{std::uint64_t(0),maximum}) {
        require(word::common_prefix_mask(difference)==oracle_mask(difference),"zero/full difference mask");++mask_checks;
    }
    for (unsigned used:{0u,1u,31u,32u,63u,64u,65u})
        for (unsigned width:{1u,31u,32u,63u,64u,65u})
            for (bool ones:{false,true}) {
                Label parent;
                for (unsigned i=0;i<std::min(used,64u);++i)
                    if (i%2==0) parent.code|=std::uint64_t(1)<<(63-i);
                if (used>0 && used<=64) parent.boundaries=std::uint64_t(1)<<(64-used);
                const auto edge=!ones || width>64 ? std::uint64_t(0) :
                    width==64 ? maximum : (std::uint64_t(1)<<width)-1;
                Label result;
                const auto length=word::append(parent,used,edge,width,result);
                if (used>64 || width>64-std::min(used,64u)) {
                    require(length==65 && result.code==0 && result.boundaries==0,"overflow sentinel or partial label");
                } else {
                    Label expected=parent;
                    for (unsigned i=0;i<width;++i)
                        if ((edge>>(width-1-i))&1) expected.code|=std::uint64_t(1)<<(63-used-i);
                    expected.boundaries|=std::uint64_t(1)<<(64-used-width);
                    require(length==used+width && result.code==expected.code && result.boundaries==expected.boundaries,
                            "append differs from independent bit placement");
                }
                ++append_checks;
            }
    // All-zero words still distinguish all 65 ancestors by completed boundaries.
    std::vector<Label> chain(65);
    for (unsigned length=1;length<=64;++length)
        chain[length].boundaries=chain[length-1].boundaries|(std::uint64_t(1)<<(64-length));
    for (unsigned a=0;a<=64;++a) for (unsigned b=0;b<=64;++b) {
        require(word::query(chain[a],chain[b])==static_cast<int>(std::min(a,b)),"zero-code ancestor rank");++scalar_queries;
    }
    for (unsigned common=0;common<64;++common) {
        const Label left{0,maximum},right{std::uint64_t(1)<<(63-common),maximum};
        require(word::query(left,right)==static_cast<int>(common),"completed boundaries before first difference");++scalar_queries;
    }
    require(width_checks==201 && mask_checks==66 && append_checks==84 && scalar_queries==4289,"scalar coverage changed");
}
int ancestor(int a,int b,const std::vector<int>& parent,const std::vector<int>& depth) {
    while(depth[a]>depth[b]) a=parent[a];
    while(depth[b]>depth[a]) b=parent[b];
    while(a!=b) {a=parent[a];b=parent[b];}
    return a;
}
void same_stats(const Stats& a,const Stats& b) {
    for (const auto& field:benchmark_work::fields)
        require(a.*field.member==b.*field.member,std::string("unchanged helper work: ")+field.name);
}
void candidate_stats(const Stats& reference,const Stats& candidate,std::uint64_t n) {
    for (const auto& field:benchmark_work::fields) {
        const std::string name(field.name);
        const auto delta=name=="initialized_slots"?3*n:name=="lca_block_scan_visits"?2*n:0;
        require(candidate.*field.member==reference.*field.member+delta,"label work delta: "+name);
    }
}
struct StringOracle {
    std::vector<std::string> codes;
    std::vector<std::vector<unsigned>> ends;
    unsigned maximum=0;
};
// Independent representation: strings, integer division, and incremental alignment.
// Leaf counts are accumulated bottom-up from the fixture's parent array below.
void strings(int vertex,const std::vector<std::vector<int>>& children,
             const std::vector<std::uint64_t>& weights,StringOracle& oracle) {
    std::uint64_t offset=0;
    for (int child:children[vertex]) {
        const auto w=weights[child],W=weights[vertex];
        unsigned width=1;std::uint64_t edge=0;
        if (children[vertex].size()!=1) {
            unsigned floor=0;for(auto value=w;value>1;value/=2)++floor;
            const unsigned k=floor==0?0:floor-1;
            const auto unit=std::uint64_t(1)<<k;
            auto start=offset;while(start%unit)++start;
            require(start+unit<=offset+w,"independent interval containment");
            width=oracle_ceil(W)-k;edge=start/unit;
        }
        require(width>0,"empty edge code");
        std::string suffix;
        for (unsigned i=0;i<width;++i) suffix.push_back(((edge>>(width-1-i))&1)?'1':'0');
        oracle.codes[child]=oracle.codes[vertex]+suffix;
        oracle.ends[child]=oracle.ends[vertex];
        oracle.ends[child].push_back(static_cast<unsigned>(oracle.codes[child].size()));
        oracle.maximum=std::max(oracle.maximum,static_cast<unsigned>(oracle.codes[child].size()));
        offset+=w;strings(child,children,weights,oracle);
    }
    require(children[vertex].empty() || offset==weights[vertex],"independent leaf partition");
    // Compare sibling suffixes as strings, including unequal widths/leading zeros.
    for (int a:children[vertex]) for (int b:children[vertex]) if(a!=b) {
        const auto prefix=oracle.codes[vertex].size();
        const auto x=oracle.codes[a].substr(prefix),y=oracle.codes[b].substr(prefix);
        require(x.compare(0,std::min(x.size(),y.size()),y,0,std::min(x.size(),y.size()))!=0,
                "sibling edge strings are prefix-related");
    }
}
template<class Lca>
Stats reference_queries(int n,const std::vector<std::vector<int>>& graph,int root,
                        const std::vector<std::pair<int,int>>& pairs,const std::vector<int>& answers) {
    Stats stats;
    { kkt_work::ScopedWorkStats scope(stats);Lca helper(n,graph,root);
      for(std::size_t i=0;i<pairs.size();++i)
          require(helper.query_depth(pairs[i].first,pairs[i].second)==answers[i],"reference parent-walk answer"); }
    require(stats.lca_calls==1 && stats.lca_queries==pairs.size(),"reference query charge");
    return stats;
}
void exercise(const std::vector<int>& canonical_parent,int layout,unsigned seed,bool hand=false) {
    const int n=static_cast<int>(canonical_parent.size());
    const auto label=[&](int v) {return layout==0?v:layout==1?n-1-v:(v+n/2)%n;};
    const int root=label(0);
    std::vector<int> parent(n),depth(n);parent[root]=root;
    std::vector<std::vector<int>> children(n);
    std::vector<std::uint64_t> weights(n,0);
    for(int v=1;v<n;++v) {
        const int p=canonical_parent[v];require(p>=0 && p<v,"fixture parent order");
        parent[label(v)]=label(p);depth[label(v)]=depth[label(p)]+1;
        children[label(p)].push_back(label(v));
    }
    for(int v=n-1;v>=0;--v) {
        if(weights[label(v)]==0)weights[label(v)]=1;
        if(v)weights[label(canonical_parent[v])]+=weights[label(v)];
    }
    for(auto& row:children) {
        if(layout==1)std::reverse(row.begin(),row.end());
        if(layout==2 && !row.empty())std::rotate(row.begin(),row.begin()+row.size()/2,row.end());
    }
    auto graph=children;
    if(layout)for(int v=0;v<n;++v)if(v!=root) {
        if(layout==1)graph[v].insert(graph[v].begin(),parent[v]);
        else graph[v].push_back(parent[v]);
    }
    const auto graph_before=graph;
    StringOracle oracle{std::vector<std::string>(n),std::vector<std::vector<unsigned>>(n),0};
    strings(root,children,weights,oracle);
    std::mt19937 rng(seed);
    std::vector<std::pair<int,int>> pairs;
    if(n<=257)for(int a=0;a<n;++a)for(int b=0;b<n;++b)pairs.emplace_back(a,b);
    else {
        for(int v=0;v<n;++v) {pairs.emplace_back(root,v);pairs.emplace_back(v,root);pairs.emplace_back(v,v);}
        for(int i=0;i<16384;++i)pairs.emplace_back(static_cast<int>(rng()%n),static_cast<int>(rng()%n));
    }
    std::vector<int> answers;answers.reserve(pairs.size());
    for(auto [a,b]:pairs)answers.push_back(depth[ancestor(a,b,parent,depth)]);
    const auto before=reference_queries<frozen_depth_reference::depth_lca>(n,graph,root,pairs,answers);
    const auto after=reference_queries<verifier_detail::depth_lca>(n,graph,root,pairs,answers);
    Stats candidate;
    {
        kkt_work::ScopedWorkStats scope(candidate);
        verifier_detail::prefix_label_depth_lca helper(n,graph,root);
        require(helper.word_eligible()==(oracle.maximum<=64),"whole-helper eligibility differs");
        require(helper.maximum_label_bits()==std::min(65u,oracle.maximum),"capped maximum length differs");
        observed_lengths[helper.maximum_label_bits()]=true;
        if(hand && layout==0) {
            // Root weights4,1,3:00,100,101. A's weights2,2 append00,10.
            const auto check=[&](int v,std::uint64_t code,std::uint64_t boundaries) {
                const auto& actual=helper.label_words(v);
                require(actual.code==code && actual.boundaries==boundaries,"literal weighted code example");
            };
            check(0,0,0);check(1,0,std::uint64_t(1)<<62);
            check(8,std::uint64_t(4)<<61,std::uint64_t(1)<<61);
            check(9,std::uint64_t(5)<<61,std::uint64_t(1)<<61);
            check(2,0,(std::uint64_t(1)<<62)|(std::uint64_t(1)<<60));
            check(3,std::uint64_t(2)<<60,(std::uint64_t(1)<<62)|(std::uint64_t(1)<<60));
            require(answers[8*n+9]==0 && answers[2*n+3]==1 && answers[1*n+2]==1 &&
                    answers[2]==0 && answers[2*n+2]==2,"literal LCA-depth example");
        }
        if(helper.word_eligible()) {
            ++word_trees;word_queries+=pairs.size();
            for(int v=0;v<n;++v) {
                Label expected;
                for(unsigned bit=0;bit<oracle.codes[v].size();++bit)
                    if(oracle.codes[v][bit]=='1')expected.code|=std::uint64_t(1)<<(63-bit);
                for(unsigned end:oracle.ends[v])expected.boundaries|=std::uint64_t(1)<<(64-end);
                const auto& actual=helper.label_words(v);
                require(actual.code==expected.code && actual.boundaries==expected.boundaries,"exact string label/boundary mismatch");
                require(oracle.ends[v].size()==static_cast<std::size_t>(depth[v]),"original-depth boundary count");
                ++label_checks;
            }
        } else {++fallback_trees;fallback_queries+=pairs.size();}
        for(std::size_t i=0;i<pairs.size();++i) {
            const auto [a,b]=pairs[i];
            require(helper.query_depth(a,b)==answers[i],"candidate independent parent-walk answer");
            if(helper.word_eligible() && a!=b && helper.label_words(a).code==helper.label_words(b).code)
                ++equal_code_distinct_pairs;
        }
    }
    require(candidate.lca_calls==1 && candidate.lca_queries==pairs.size(),"candidate single query charge");
    same_stats(before,after);candidate_stats(before,candidate,static_cast<std::uint64_t>(n));
    require(before.lca_vertices==static_cast<std::uint64_t>(n) && before.lca_euler_entries==2ULL*n-1,"retained preprocessing dimensions");
    require(graph==graph_before,"helper modified topology/order");
    maximum_tree_depth=std::max(maximum_tree_depth,*std::max_element(depth.begin(),depth.end()));
    ++trees;queries+=pairs.size();
}
std::vector<int> fixture(int n,int shape) {
    std::vector<int> parent(n,0);std::mt19937 rng(12347u+static_cast<unsigned>(n*17+shape));
    for(int v=1;v<n;++v)parent[v]=shape==0?v-1:shape==1?0:shape==2?(v-1)/2:
        shape==3?(v-1)/4:shape==4?(v<n/2?v-1:n/2-1):static_cast<int>(rng()%v);
    return parent;
}
void layouts(const std::vector<int>& parent,unsigned seed,bool hand=false) {
    for(int layout=0;layout<3;++layout)exercise(parent,layout,seed+static_cast<unsigned>(layout),hand);
}
} // namespace
int main() {
    try {
        scalar_oracles();
        for(int n:{1,2,3,4,5,7,8,9,15,16,17,31,32,33,63,64,65,
                   127,128,129,255,256,257,1023,1024,1025,2048})
            for(int shape=0;shape<6;++shape)layouts(fixture(n,shape),static_cast<unsigned>(n*37+shape));
        for(int n:{66,67,513})layouts(fixture(n,0),static_cast<unsigned>(n));
        std::vector<int> weighted{0};
        for(int leaves:{1,2,3,4,5,7,8,9}) {
            const auto child=static_cast<int>(weighted.size());weighted.push_back(0);
            if(leaves>1)for(int i=0;i<leaves;++i)weighted.push_back(child);
        }
        require(weighted.size()==47,"weighted fixture size");layouts(weighted,991);
        std::vector<int> late{0,0};
        for(int v=2;v<=66;++v)late.push_back(v==2?0:v-1);
        late.push_back(0);require(late.size()==68,"late-overflow fixture size");layouts(late,997);
        layouts({0,0,1,1,2,2,3,3,0,0,9,9,9},999,true);
        require(trees==504 && queries==6276084,"complete matrix coverage changed");
        require(word_trees>0 && fallback_trees>0 && word_trees+fallback_trees==trees,"missing whole-helper mode");
        require(word_queries+fallback_queries==queries && word_queries>0 && fallback_queries>0,"missing mode queries");
        for(unsigned bits:{0u,1u,31u,32u,63u,64u,65u})require(observed_lengths[bits],"missing width endpoint");
        require(maximum_tree_depth==2047 && equal_code_distinct_pairs>0 && label_checks>0,"missing deep/zero-word coverage");
        std::cout<<"prefix_label_depth_test pass policies=3 trees="<<trees<<" queries="<<queries
                 <<" width_checks="<<width_checks<<" mask_checks="<<mask_checks<<" append_checks="<<append_checks
                 <<" scalar_queries="<<scalar_queries<<" word_trees="<<word_trees<<" fallback_trees="<<fallback_trees
                 <<" word_queries="<<word_queries<<" fallback_queries="<<fallback_queries<<" label_checks="<<label_checks
                 <<" equal_code_distinct_pairs="<<equal_code_distinct_pairs<<" maximum_depth="<<maximum_tree_depth<<'\n';
        return 0;
    } catch(const std::exception& error) {std::cerr<<"prefix_label_depth_test: "<<error.what()<<'\n';return 1;}
}
