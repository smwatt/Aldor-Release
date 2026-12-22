/* Independent finite/integer oracles for machine helpers and FOAM adapters. */
#include "machineops.h"
#include "foamc_bits.h"
#include "foamc_int.h"
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
__extension__ typedef unsigned __int128 wide;
__extension__ typedef __int128 signed_wide;
static uint64_t state=UINT64_C(0xA1D0B46B9C71);
static uint64_t random64(void) {state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static unsigned long checks;
#define CHECK(p) do {++checks;if(!(p)){fprintf(stderr,"FAIL line %d check %lu\n",__LINE__,checks);return 1;}} while(0)
static unsigned reference_pop(uint64_t x) {unsigned n=0;for(unsigned i=0;i<64;++i)n+=(unsigned)((x>>i)&1);return n;}
static unsigned reference_clz(uint64_t x) {unsigned n=64;while(x){--n;x>>=1;}return n;}
static unsigned reference_ctz(uint64_t x) {unsigned n=0;if(!x)return 64;while(!(x&1)){++n;x>>=1;}return n;}
static uint64_t reference_reverse(uint64_t x) {uint64_t y=0;for(unsigned i=0;i<64;++i){y=(y<<1)|(x&1);x>>=1;}return y;}
static uint64_t reference_bytes(uint64_t x) {uint64_t y=0;for(unsigned i=0;i<8;++i){y=(y<<8)|(x&255);x>>=8;}return y;}
static uint64_t reference_compress(uint64_t x,uint64_t m) {uint64_t y=0;unsigned j=0;for(unsigned i=0;i<64;++i)if((m>>i)&1){y|=((x>>i)&1)<<j;++j;}return y;}
static uint64_t reference_expand(uint64_t x,uint64_t m) {uint64_t y=0;unsigned j=0;for(unsigned i=0;i<64;++i)if((m>>i)&1){y|=((x>>j)&1)<<i;++j;}return y;}
static int scalar(uint64_t x) {
    CHECK(machine_popcount64(x)==reference_pop(x));
    CHECK(machine_clz64(x)==reference_clz(x));
    CHECK(machine_ctz64(x)==reference_ctz(x));
    CHECK(machine_reverse64(x)==reference_reverse(x));
    CHECK(machine_bswap64(x)==reference_bytes(x));
    return 0;
}
static int narrow(uint64_t raw) {
#define WIDTH(W,T) do {uint64_t m=UINT64_MAX>>(64-W),x=raw&m; \
 CHECK(foamc_b##W##_popcount((T)raw)==reference_pop(x)); \
 CHECK(foamc_b##W##_clz((T)raw)==reference_clz(x)-(64-W)); \
 CHECK(foamc_b##W##_ctz((T)raw)==(x?reference_ctz(x):W)); \
 CHECK((uint64_t)foamc_b##W##_reverse1((T)raw)==reference_reverse(x)>>(64-W)); \
} while(0)
    WIDTH(1,uint8_t); WIDTH(2,uint8_t); WIDTH(4,uint8_t); WIDTH(8,uint8_t);
    WIDTH(16,uint16_t); WIDTH(32,uint32_t); WIDTH(64,uint64_t);
#undef WIDTH
    return 0;
}
static int pair(uint64_t a,uint64_t b) {
    uint64_t high,low=machine_mul64(a,b,&high);
    wide product=(wide)a*b;
    signed_wide sa=(signed_wide)a-((a>>63)?((signed_wide)1<<64):0);
    signed_wide sb=(signed_wide)b-((b>>63)?((signed_wide)1<<64):0);
    signed_wide sp=sa*sb;
    CHECK(low==(uint64_t)product && high==(uint64_t)(product>>64));
    CHECK(foamc_i64_mul_overflow(a,b,FOAMC_UNSIGNED)==(unsigned)(product>UINT64_MAX));
    CHECK(foamc_i64_mul_overflow(a,b,FOAMC_SIGNED)==(unsigned)(sp<INT64_MIN || sp>INT64_MAX));
    CHECK(machine_compress64(a,b)==reference_compress(a,b));
    CHECK(machine_expand64(a,b)==reference_expand(a,b));
    for(unsigned cin=0;cin<=1;++cin) {
        foamc_word_pair sum=foamc_word_addstep_value(a,b,cin),diff=foamc_word_substep_value(a,b,cin);
        wide exact=(wide)a+b+cin;
        CHECK(sum.low==(uint64_t)exact && sum.high==(uint64_t)(exact>>64));
        CHECK(diff.low==(uint64_t)((wide)a-b-cin) && diff.high==(unsigned)((wide)a<(wide)b+cin));
    }
    if(b) {
        uint64_t hi=a%b,r,q=machine_divstep64(hi,a,b,&r);
        wide n=((wide)hi<<64)|a;
        CHECK(q==(uint64_t)(n/b) && r==(uint64_t)(n%b));
        hi=b-1;q=machine_divstep64(hi,UINT64_MAX,b,&r);n=((wide)hi<<64)|UINT64_MAX;
        CHECK(q==(uint64_t)(n/b) && r==(uint64_t)(n%b));
    }
    foamc_bits128 v={a,b};
    CHECK(foamc_b128_popcount(v)==reference_pop(a)+reference_pop(b));
    CHECK(foamc_b128_clz(v)==(b?reference_clz(b):64+reference_clz(a)));
    CHECK(foamc_b128_ctz(v)==(a?reference_ctz(a):64+reference_ctz(b)));
    foamc_bits128 reversed=foamc_b128_reverse1(v),bytes=foamc_b128_reverse8(v);
    CHECK(reversed.lo==reference_reverse(b) && reversed.hi==reference_reverse(a));
    CHECK(bytes.lo==reference_bytes(b) && bytes.hi==reference_bytes(a));
    return 0;
}
int main(void) {
    static const uint64_t edges[]={0,1,2,3,UINT32_MAX,UINT64_C(1)<<32,(UINT64_C(1)<<32)+1,(UINT64_C(1)<<63)-1,UINT64_C(1)<<63,(UINT64_C(1)<<63)+1,UINT64_MAX-1,UINT64_MAX};
    unsigned limit=256;
#ifdef P2_EXHAUSTIVE16
    limit=65536;
#endif
    for(unsigned i=0;i<limit;++i) {if(scalar(i)||narrow(i|UINT64_C(0xFEDCBA9876540000)))return 1;}
    for(unsigned i=0;i<64;++i) {if(scalar(UINT64_C(1)<<i)||narrow(UINT64_C(1)<<i))return 1;}
    for(unsigned i=0;i<sizeof(edges)/sizeof(*edges);++i) {
        if(scalar(edges[i])||narrow(edges[i]))return 1;
        for(unsigned j=0;j<sizeof(edges)/sizeof(*edges);++j)if(pair(edges[i],edges[j]))return 1;
    }
    for(unsigned i=0;i<4096;++i) {uint64_t a=random64(),b=random64();if(scalar(a)||narrow(a)||pair(a,b))return 1;}
    {uint64_t a=0,b=1,h;machine_mul64(a++,b++,&h);CHECK(a==1&&b==2);}
    printf("PASS %lu\n",checks);return 0;
}
