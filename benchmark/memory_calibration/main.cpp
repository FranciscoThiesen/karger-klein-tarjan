#include "data.hpp"
#include "rusage_observer.hpp"
#include <charconv>
#include <cstring>
#include <iostream>
#include <string>
#include <sys/sysctl.h>
#include <sys/utsname.h>

namespace {
using namespace memory_calibration;
volatile std::uint64_t checksum_sink=0;

std::uint64_t clock_ns(clockid_t id) {
    timespec t{};
    require(clock_gettime(id,&t)==0 && t.tv_sec>=0 && t.tv_nsec>=0 && t.tv_nsec<1000000000,"clock read failed");
    require(std::uint64_t(t.tv_sec)<=UINT64_MAX/1000000000,"clock overflow");
    return std::uint64_t(t.tv_sec)*UINT64_C(1000000000)+std::uint64_t(t.tv_nsec);
}
std::uint64_t number(const char* text) {
    std::uint64_t value=0;
    const auto end=text+std::strlen(text);
    const auto parsed=std::from_chars(text,end,value);
    require(parsed.ec==std::errc{} && parsed.ptr==end && text!=end,"invalid unsigned decimal");
    return value;
}
std::uint64_t integer_sysctl(const char* name) {
    unsigned char bytes[8]{};std::size_t size=sizeof(bytes);
    require(sysctlbyname(name,bytes,&size,nullptr,0)==0 && (size==4 || size==8),"required integer sysctl unavailable");
    if(size==4) { std::uint32_t value=0;std::memcpy(&value,bytes,4);return value; }
    std::uint64_t value=0;std::memcpy(&value,bytes,8);return value;
}
std::string string_sysctl(const char* name) {
    char bytes[128]{};std::size_t size=sizeof(bytes);
    require(sysctlbyname(name,bytes,&size,nullptr,0)==0 && size>0 && size<=sizeof(bytes) && bytes[size-1]=='\0',"required string sysctl unavailable");
    return std::string(bytes,size-1);
}
void quoted(std::ostream& out,const std::string& value) {
    constexpr char hex[]="0123456789abcdef";
    out<<'"';
    for(unsigned char c:value) {
        if(c=='"' || c=='\\')out<<'\\'<<char(c);
        else if(c<32)out<<"\\u00"<<hex[c>>4]<<hex[c&15];
        else out<<char(c);
    }
    out<<'"';
}
struct Geometry {
    std::string machine,names[2];
    std::uint64_t translated,line,page,sysctl_page,l1[2],l2[2],cpus_per_l2[2];
    Geometry() {
        utsname u{};require(uname(&u)==0,"uname failed");machine=u.machine;
        translated=integer_sysctl("sysctl.proc_translated");
        require(machine=="arm64" && translated==0,"native arm64 process required");
        const auto p=getpagesize();require(p>0,"page size unavailable");page=static_cast<std::uint64_t>(p);
        sysctl_page=integer_sysctl("hw.pagesize");line=integer_sysctl("hw.cachelinesize");
        require(page==sysctl_page && line>0 && (line&(line-1))==0 && (page&(page-1))==0 && alignment%line==0 && alignment%page==0,"unsupported native geometry");
        for(int level=0;level<2;++level) {
            const auto key="hw.perflevel"+std::to_string(level)+".";
            names[level]=string_sysctl((key+"name").c_str());
            l1[level]=integer_sysctl((key+"l1dcachesize").c_str());
            l2[level]=integer_sysctl((key+"l2cachesize").c_str());
            cpus_per_l2[level]=integer_sysctl((key+"cpusperl2").c_str());
            require(l1[level]>0 && l2[level]>0 && cpus_per_l2[level]>0,"empty performance-level geometry");
        }
    }
    void print(std::ostream& out) const {
        out<<"{\"compiled_arch\":\"arm64\",\"uname_machine\":";quoted(out,machine);
        out<<",\"sysctl_proc_translated\":"<<translated<<",\"cache_line_bytes\":"<<line
           <<",\"getpagesize_bytes\":"<<page<<",\"hw_pagesize_bytes\":"<<sysctl_page<<",\"perflevels\":[";
        for(int i=0;i<2;++i) {
            if(i)out<<',';
            out<<"{\"index\":"<<i<<",\"name\":";quoted(out,names[i]);
            out<<",\"l1d_bytes\":"<<l1[i]<<",\"l2_bytes\":"<<l2[i]<<",\"cpus_per_l2\":"<<cpus_per_l2[i]<<'}';
        }
        out<<"]}";
    }
};
std::uint64_t touch(const Data& data) {
    const volatile std::uint32_t* order=data.order.data();
    const volatile std::uint32_t* next=data.next.data();
    std::uint64_t sum=0;
    for(std::size_t i=0;i<data.n;++i)sum+=order[i];
    for(std::size_t i=0;i<data.n;++i)sum+=next[i];
    checksum_sink=sum;
    return sum;
}
void check_result(const Result& got,const Result& expected_value) {
    require(got==expected_value,"kernel checksum/terminal oracle mismatch");
}
template<class Function> void expect_failure(Function f) {
    bool rejected=false;
    try { f(); }catch(const std::runtime_error&) { rejected=true; }
    require(rejected,"negative oracle fixture was accepted");
}
void self_test() {
    std::uint64_t cases=0,calls=0;
    for(std::size_t n:{8u,16u,64u,256u})for(std::uint64_t seed:{UINT64_C(0),UINT64_C(1),UINT64_C(17),UINT64_MAX}) {
        Data data(n,seed);const auto fingerprint=data.fingerprint();
        std::vector<std::uint64_t> counts;
        for(auto count:{UINT64_C(8),std::uint64_t(n),std::uint64_t(n+8),std::uint64_t(8*n)})
            if(std::find(counts.begin(),counts.end(),count)==counts.end())counts.push_back(count);
        for(auto loads:counts) {
            const auto oracle=expected(data,loads);
            for(std::size_t k=0;k<4;++k) {
                check_result(kernels[k](data.next.data(),data.order.data(),n,loads,data.heads),oracle[k]);++calls;
            }
            require(data.fingerprint()==fingerprint,"kernel changed input");++cases;
        }
        validate(data.next.data(),data.order.data(),n);
    }
    Data data(16,29);
    auto saved=data.order[0];data.order[0]=data.order[1];
    expect_failure([&]{validate(data.next.data(),data.order.data(),data.n);});data.order[0]=saved;
    data.order[0]=16;expect_failure([&]{validate(data.next.data(),data.order.data(),data.n);});data.order[0]=saved;
    saved=data.next[data.order[0]];data.next[data.order[0]]=16;
    expect_failure([&]{validate(data.next.data(),data.order.data(),data.n);});data.next[data.order[0]]=saved;
    data.next[data.order[0]]=data.order[0];
    expect_failure([&]{validate(data.next.data(),data.order.data(),data.n);});data.next[data.order[0]]=saved;
    const auto oracle=expected(data,32);
    auto wrong=oracle[0];++wrong.checksum;expect_failure([&]{check_result(wrong,oracle[0]);});
    wrong=oracle[1];wrong.tails[7]^=1;expect_failure([&]{check_result(wrong,oracle[1]);});
    expect_failure([&]{expected(data,7);});
    expect_failure([]{Array invalid(12);});
    require(cases==60 && calls==240,"self-test fixture count");
    std::cout<<"PASS memory_calibration cases="<<cases<<" kernel_calls="<<calls<<" negative_cases=8\n";
}
}

int main(int argc,char** argv) {
    try {
        if(argc==2 && std::string(argv[1])=="--self-test") { self_test();return 0; }
        require(argc==5 || argc==7,"usage: memory_calibration --bytes W --seed S [--loads L] | --self-test");
        std::uint64_t bytes=0,seed=0,loads=default_loads;
        bool have_bytes=false,have_seed=false,have_loads=false;
        for(int i=1;i<argc;i+=2) {
            const std::string flag(argv[i]);const auto value=number(argv[i+1]);
            if(flag=="--bytes") { require(!have_bytes,"duplicate --bytes");bytes=value;have_bytes=true; }
            else if(flag=="--seed") { require(!have_seed,"duplicate --seed");seed=value;have_seed=true; }
            else if(flag=="--loads") { require(!have_loads,"duplicate --loads");loads=value;have_loads=true; }
            else require(false,"unknown argument");
        }
        require(have_bytes && have_seed && bytes>=4096 && bytes<=64*1024*1024 && (bytes&(bytes-1))==0,"working-set size outside fixed range");
        const auto n=static_cast<std::size_t>(bytes/sizeof(std::uint32_t));
        require(loads>=n && loads<=maximum_loads && loads%n==0 && loads%8==0,"measurement loads must cover an integral number of cycles");
        const Geometry geometry;Data data(n,seed);
        const auto oracle=expected(data,loads);
        const auto fingerprint=data.fingerprint();
        for(const auto& result:oracle)require(result.checksum==loads/n*std::uint64_t(n)*(n-1)/2,"full-cycle independent checksum");
        kkt_rusage_observer::Observer observer;
        const auto input_base=reinterpret_cast<std::uintptr_t>(data.next.data());
        const auto index_base=reinterpret_cast<std::uintptr_t>(data.order.data());
        require(input_base%alignment==0 && index_base%alignment==0,"allocation alignment");
        std::cout<<"{\"schema\":\"memory_calibration_metadata_v1\",\"bytes\":"<<bytes<<",\"elements\":"<<n
                 <<",\"seed\":"<<seed<<",\"loads_per_call\":"<<loads<<",\"rounds\":4,\"rows\":20"
                 <<",\"allocation_alignment\":"<<alignment<<",\"target_base\":"<<input_base<<",\"index_base\":"<<index_base
                 <<",\"owned_array_peak_bytes\":"<<2*bytes+((n+63)/64)*8<<",\"fingerprint\":"<<fingerprint<<",\"geometry\":";
        geometry.print(std::cout);std::cout<<",\"validation\":\"pass\"}\n"<<std::flush;
        std::size_t position=0;
        for(int round=-1;round<4;++round)for(int slot=0;slot<4;++slot) {
            const int k=round<0?slot:(round+slot)%4;
            const auto setup_checksum=touch(data);
            Kernel function=kernels[k];Result result;
            const auto before=kkt_rusage_observer::read(observer.pid);
            const auto utc_start=clock_ns(CLOCK_REALTIME),cpu_start=clock_ns(CLOCK_PROCESS_CPUTIME_ID);
            const auto wall_start=clock_ns(CLOCK_MONOTONIC_RAW);
            result=function(data.next.data(),data.order.data(),n,loads,data.heads);
            const auto wall_end=clock_ns(CLOCK_MONOTONIC_RAW);
            const auto cpu_end=clock_ns(CLOCK_PROCESS_CPUTIME_ID),utc_end=clock_ns(CLOCK_REALTIME);
            const auto after=kkt_rusage_observer::read(observer.pid);
            const bool valid=observer.valid_pair(before,after);
            if(!valid) { observer.print_pair(std::cerr,before,after,false);std::cerr<<'\n'; }
            require(valid && wall_end>wall_start && cpu_end>cpu_start && utc_end>=utc_start,"counter/clock failure");
            observer.previous=after;observer.have_previous=true;
            checksum_sink=result.checksum;
            check_result(result,oracle[k]);require(data.fingerprint()==fingerprint,"kernel changed arrays");
            std::cout<<"{\"schema\":\"memory_calibration_call_v1\",\"position\":"<<position++<<",\"kernel\":\""<<names[k]
                     <<"\",\"round\":"<<round<<",\"kernel_position\":"<<slot<<",\"warmup\":"<<(round<0?"true":"false")
                     <<",\"bytes\":"<<bytes<<",\"elements\":"<<n<<",\"seed\":"<<seed<<",\"target_loads\":"<<loads
                     <<",\"index_loads\":"<<(k==2?loads:0)<<",\"unique_target_elements\":"<<n
                     <<",\"active_target_bytes\":"<<bytes<<",\"active_index_bytes\":"<<(k==2?bytes:0)
                     <<",\"fingerprint\":"<<fingerprint<<",\"setup_checksum\":"<<setup_checksum
                     <<",\"checksum\":"<<result.checksum<<",\"tails\":[";
            for(std::size_t i=0;i<8;++i) { if(i)std::cout<<',';std::cout<<result.tails[i]; }
            std::cout<<"],\"wall_clock\":\"CLOCK_MONOTONIC_RAW\",\"wall_ns\":"<<wall_end-wall_start
                     <<",\"cpu_ns\":"<<cpu_end-cpu_start<<",\"utc_start_ns\":"<<utc_start<<",\"utc_end_ns\":"<<utc_end
                     <<",\"rusage\":";observer.print_pair(std::cout,before,after,true);
            std::cout<<",\"oracle\":\"pass\",\"validation\":\"pass\"}\n"<<std::flush;
        }
        require(position==20,"row count mismatch");return 0;
    }catch(const std::exception& error) {
        std::cerr<<"memory_calibration: "<<error.what()<<'\n';return 1;
    }
}
