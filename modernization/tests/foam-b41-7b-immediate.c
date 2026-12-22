/* B41.7b: signed IData/full-product boundary oracle. Native64 only. */
#include "foam_c.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static size_t checks;
static void check(int yes) { if(!yes) {fprintf(stderr,"immediate check %zu failed\n",checks);abort();} ++checks; }
static uint64_t state=41702;
static uint64_t next(void) {state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static int64_t signedBits(uint64_t u) {int64_t s;memcpy(&s,&u,8);return s;}
static void value(int64_t v) {
    FiBox b=123;FiBool valid=7;int64_t out;
    const int64_t bound=INT64_C(1)<<(FOAM_BOX_IDATA_BITC-1);
    int fit=v>=-bound && v<bound;
    fiTryBoxIDataInline((FiWord)(uint64_t)v,&b,&valid);
    check(valid==fit);check(fit||b==0);
    if(fit) {check(fiIsBoxIDataInline(b));check(foamBoxAsIData(b,&out)&&out==v);check(fiUnboxIDataInline(b)==(uint64_t)v);}
}
static void product(int64_t x,int64_t y) {
    uint64_t lo,hi,a=(uint64_t)x,b=(uint64_t)y;
    foamc_word_pair pair=foamc_word_mul_value(a,b);lo=pair.low;hi=pair.high;
    if(x<0)hi-=b;if(y<0)hi-=a;
    __int128 exact=(__int128)x*y;__uint128_t bits=(__uint128_t)exact;
    check(lo==(uint64_t)bits);check(hi==(uint64_t)(bits>>64));
    int negative=(hi>>63)!=0;uint64_t ml=lo,mh=hi;
    if(negative){mh=~mh+(ml==0);ml=0-ml;}
    __uint128_t magnitude=exact<0?(__uint128_t)(-exact):(__uint128_t)exact;
    check(ml==(uint64_t)magnitude);check(mh==(uint64_t)(magnitude>>64));
}
int main(int argc,char **argv) {
    if(argc>1){ /* Every non-IData class must take the established type error. */
        FiBox invalid=(FiBox)strtoull(argv[1],0,16);(void)fiUnboxIDataInline(invalid);return 99;
    }
    int64_t bound=INT64_C(1)<<(FOAM_BOX_IDATA_BITC-1);
    int64_t edges[]={INT64_MIN,INT64_MAX,-bound-1,-bound,-bound+1,-1,0,1,bound-2,bound-1,bound,INT32_MIN,INT32_MAX};
    for(size_t i=0;i<sizeof(edges)/sizeof(*edges);i++){value(edges[i]);for(size_t k=0;k<sizeof(edges)/sizeof(*edges);k++)product(edges[i],edges[k]);}
    for(unsigned i=0;i<10000;i++){
        uint64_t mask=(UINT64_C(1)<<FOAM_BOX_IDATA_BITC)-1;
        int64_t x=foamBoxSignExtend(next()&mask,FOAM_BOX_IDATA_BITC),y=foamBoxSignExtend(next()&mask,FOAM_BOX_IDATA_BITC);
        __int128 sum=(__int128)x+y;check(sum>=INT64_MIN&&sum<=INT64_MAX);
        value((int64_t)sum);value(signedBits(next()));product(x,y);
    }
    for(unsigned t=0;t<8;t++)if(t!=FOAM_BOX_IDATA){FiBox b;
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        b=t;
#else
        b=(UINT64_C(0x7ff8)+t)<<48;
#endif
        check(!fiIsBoxIDataInline(b));}
    printf("%zu immediate boundary checks passed\n",checks);return 0;
}
