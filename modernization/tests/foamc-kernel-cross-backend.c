#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include "foamc_adapter.h"
#include "foamc_dispatch.h"
static uint64_t seed=UINT64_C(0x9e3779b97f4a7c15);
static uint64_t next(void) {
    uint64_t x=seed;
    x^=x>>12;x^=x<<25;x^=x>>27;
    seed=x;return x*UINT64_C(2685821657736338717);
}
static foamc_value val(uint64_t lo,uint64_t hi) {
    foamc_value a;a.bits.lo=lo;a.bits.hi=hi;return a;
}
/* Compare actual C99 fast path with the interpreter dispatcher. */
#define CHECK_BITS(W,T,OP,SEM) do {                                          \
    foamc_request rq={FOAMC_OP_##SEM,W,FOAMC_UNSIGNED,FOAMC_WRAP,0,0,0};             \
    foamc_value args[2]={val(a,0),val(b,0)};foamc_result out;                  \
    assert(foamc_eval(&rq,args,2,&out)==FOAMC_OK);                             \
    assert(out.values[0].bits.lo==foamc_Bits##W##_##OP((T)a,(T)b));       \
    checks++;                                                              \
}while(0)
static int checks=0;
int main(void) {
    const unsigned widths[]={32,64};
    for(unsigned i=0;i<1000;i++) {
        uint64_t a=next(),b=next();
        for(unsigned j=0;j<2;j++) {
            unsigned w=widths[j],maskbits=w==64?64:w;
            uint64_t m=w==64?UINT64_MAX:((UINT64_C(1)<<maskbits)-1);
            foamc_request rq={FOAMC_OP_ADD,w,FOAMC_UNSIGNED,FOAMC_WRAP,0,0,0};
            foamc_value args[2]={val(a&m,0),val(b&m,0)};
            foamc_result out;
            assert(foamc_eval(&rq,args,2,&out)==FOAMC_OK);
            assert(out.values[0].bits.lo==((a+b)&m));checks++;
        }
        CHECK_BITS(1,FiBits1,And,AND);CHECK_BITS(2,FiBits2,Or,OR);
        CHECK_BITS(4,FiBits4,Xor,XOR);CHECK_BITS(8,FiBits8,Nand,NAND);
        CHECK_BITS(16,FiBits16,AndNot,ANDNOT);
        CHECK_BITS(32,FiBits32,And,AND);CHECK_BITS(64,FiBits64,Xor,XOR);
        /* 128-bit C99 adapter and interpreter must return identical limbs. */
        FiBits128 x={a,next()},y={b,next()};
        foamc_request rq={FOAMC_OP_ADD,128,FOAMC_UNSIGNED,FOAMC_WRAP,0,0,0};
        foamc_value args[2]={val(x.lo,x.hi),val(y.lo,y.hi)};
        foamc_result out;
        assert(foamc_eval(&rq,args,2,&out)==FOAMC_OK);
        FiBits128 z=foamc_Nat128_Add(x,y);
        assert(out.count==1 && out.values[0].bits.lo==z.lo &&
               out.values[0].bits.hi==z.hi);checks++;
    }
    printf("PASS %d direct-C99/interpreter semantic parity checks\n",checks);
    return 0;
}
