/* Exact-source helper, supplied by foam-darwin-roots.py. No memory is read at
 * these synthetic addresses; the gateway records intervals for an independent
 * byte-level ownership oracle. */
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <utility>
#include <vector>
#include <algorithm>
#define local static
using Length=unsigned long;
using CBool=int;
static constexpr unsigned LgPgSize=12;
static constexpr unsigned PgSize=1U<<LgPgSize;
static constexpr char PgForeign='x';
static char *heapStart,*heapEnd;
static char pgMap[16];
static std::vector<std::pair<uintptr_t,uintptr_t>> scans;
static int stoGcMarkRangeOuter(void **a,void **z,int,CBool) {
    scans.emplace_back((uintptr_t)a,(uintptr_t)z);return 0;
}
#include "darwin-roots-helper.inc"
static unsigned passed;
#define CHECK(x) do {if(!(x)){std::fprintf(stderr,"FAIL %s at %d\n",#x,__LINE__);std::exit(1);}++passed;}while(0)
static void verify(uintptr_t lo,uintptr_t hi) {
    scans.clear();stoGcMarkDarwinRoots((void*)lo,(void*)hi);
    uintptr_t previous=lo;
    for(auto [a,z]:scans) {
        CHECK(a>=lo && z<=hi && a<z && a>=previous);previous=z;
    }
    if(lo>=hi){CHECK(scans.empty());return;}
    for(uintptr_t p=lo;p<hi;++p) {
        bool expected=p<(uintptr_t)heapStart || p>=(uintptr_t)heapEnd ||
            pgMap[(p-(uintptr_t)heapStart)>>LgPgSize]==PgForeign;
        unsigned found=0;
        for(auto [a,z]:scans)found+=(a<=p && p<z);
        if(found!=unsigned(expected)) {
            std::fprintf(stderr,"FAIL ownership at %lx\n",(unsigned long)p);std::exit(1);
        }
    }
    ++passed;
}
int main() {
    for(uintptr_t base : {uintptr_t(0x100000),UINTPTR_MAX-uintptr_t(0x1ffff)}) {
        heapStart=(char*)base;heapEnd=(char*)(base+16*PgSize);
        /* Every actual owned classification, including free and metadata. */
        for(char owned : {'f','b','+','m','t','d','r'}) {
            for(unsigned i=0;i<16;++i)pgMap[i]=(i%3==1)?PgForeign:owned;
            for(auto [a,z]:std::vector<std::pair<int,int>>{
                {-4096,-8},{65536,69624},{0,0},{4096,4095},
                {23,4090},{4099,4127},{4103,8203},
                {-128,128},{65408,65664},{-128,65664},
                {16384,32768},{PgSize,2*PgSize},{2*PgSize,3*PgSize}})
                verify(base+a,base+z);
            /* Two accessible regions separated by an unmapped/protected gap.
             * The oracle never permits a callback outside either region. */
            verify(base+3,base+4090);verify(base+8199,base+16377);
            /* A coalesced adjacent VM pair has the same byte-level coverage. */
            verify(base,base+8192);verify(base+8192,base+16384);
            verify(base,base+16384);
        }
    }
    std::printf("DARWIN ROOT INTERVALS PASS %u owned_bytes=0\n",passed);
}
