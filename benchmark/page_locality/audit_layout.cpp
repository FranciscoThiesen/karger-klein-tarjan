// Independent replay of the two page-preserving placements. Every slot and
// every endpoint is checked. Addresses below are offsets from a page-aligned map.
#include "../contraction_hotset_replay/replay.hpp"
#include <array>
#include <iostream>
#include <numeric>
#include <set>

namespace {
using namespace contraction_hotset;
constexpr unsigned entries=65536, per_line=32, per_page=4096, pages=16;
using Index=std::array<unsigned,entries>;

void audit(unsigned seed) {
    Trace trace(contraction_replay::fixture("leaf_hierarchy4",entries,seed));
    Replay replay(trace);
    require(replay.hot.size()==entries/4, "unexpected hot count");
    Index packed{},rotated{};
    // Construct the two inverse permutations by the timed algorithm.
    std::iota(packed.begin(),packed.end(),0);
    for(unsigned start=0;start<entries;start+=per_page) {
        auto begin=packed.begin()+start;
        std::stable_partition(begin,begin+per_page,[&](unsigned v){return replay.incidence[v]>1;});
    }
    rotated=packed;
    for(unsigned page=0;page<pages;++page) {
        auto begin=rotated.begin()+page*per_page;
        std::rotate(begin,begin+page*(per_page/4)%per_page,begin+per_page);
    }

    Index ix{},iy{};
    std::array<std::set<unsigned>,pages> raw_columns,rotated_columns;
    std::array<int,entries/per_line> line_rename;
    line_rename.fill(-1);
    for(unsigned p=0;p<entries;++p) {
        ix[packed[p]]=p;
        iy[rotated[p]]=p;
    }
    for(unsigned v=0;v<entries;++v) {
        const unsigned x=ix[v],y=iy[v],page=v/per_page;
        require(packed[x]==v && rotated[y]==v,"not inverse");
        require(x/per_page==page && y/per_page==page,"changed reference page");
        const unsigned shift=page*(per_page/4)%per_page;
        require(y==page*per_page+(x%per_page+per_page-shift)%per_page,"wrong rotation");
        require(x%per_line==y%per_line,"changed position in line");
        const int old_line=int(x/per_line),new_line=int(y/per_line);
        if(line_rename[old_line]==-1) line_rename[old_line]=new_line;
        require(line_rename[old_line]==new_line,"line split");
        if(replay.incidence[v]>1) {
            raw_columns[page].insert((x%per_page)/per_line);
            rotated_columns[page].insert((y%per_page)/per_line);
        }
    }
    std::set<int> destinations(line_rename.begin(),line_rename.end());
    require(!destinations.count(-1) && destinations.size()==line_rename.size(),"line rename not bijective");
    uint64_t changed=0,accesses=0;
    for(const auto& edge:trace.original.graph_edges) for(int v:{edge.from,edge.to}) {
        const unsigned x=ix[v],y=iy[v];
        require(x/per_page==y/per_page && unsigned(line_rename[x/per_line])==y/per_line,"trace differs");
        require(trace.component[packed[x]]==trace.component[rotated[y]],"mapped value differs");
        ++accesses; changed+=x!=y;
    }
    const auto print=[&](auto& columns) {
        std::cout<<"[";
        for(unsigned page=0;page<pages;++page) {
            if(page) std::cout<<",";
            std::cout<<"\"";
            for(unsigned line=0;line<per_page/per_line;++line)
                std::cout<<(columns[page].count(line)?'1':'0');
            std::cout<<"\"";
        }
        std::cout<<"]";
    };
    std::cout<<"{\"graph_seed\":"<<seed<<",\"fingerprint\":"<<trace.input_fingerprint
        <<",\"distinct_map_lines\":"<<line_rename.size()<<",\"references\":"<<accesses
        <<",\"reencoded_endpoint_occurrences\":"<<changed<<",\"within_page_hot_lines\":";
    print(raw_columns); std::cout<<",\"rotated_hot_lines\":"; print(rotated_columns);std::cout<<"}\n";
}
}
int main(){audit(19000013);audit(19000043);}
