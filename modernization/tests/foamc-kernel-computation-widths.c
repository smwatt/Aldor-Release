/* Check every width-specific C99 inline routine against the independently
 * tested 128-bit reference kernel, for all ordinary/Sat/Chk computations.
 * No compiler-dependent extensions and no signed integer UB. */
#include "foamc_int.h"
#include "foamc_dispatch.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

static uint64_t state=UINT64_C(0x835b1a927eeb03ad),checks=0;
static uint64_t rng(void){
    uint64_t x=state;x^=x>>12;x^=x<<25;x^=x>>27;
    state=x;return x*UINT64_C(2685821657736338717);
}
#define CHECK_RES(W,NAM,EXPR) do {                              \
    foamc_arithmetic_result v;                                     \
    foamc_status st=foamc_integer_##NAM(foamc_make(a,0),foamc_make(b,0),     \
                    W,sg,mode,&v);                              \
    foamc_i##W##_result z=(EXPR);                                  \
    assert(st==FOAMC_OK && v.value.lo==z.value &&                 \
           v.value.hi==0 && v.overflow==z.overflow);++checks;   \
} while(0)
#define CHECK_UN(W,NAM,EXPR) do {                               \
    foamc_arithmetic_result v;                                     \
    foamc_status st=foamc_integer_##NAM(foamc_make(a,0),                 \
                    W,sg,mode,&v);                              \
    foamc_i##W##_result z=(EXPR);                                  \
    assert(st==FOAMC_OK && v.value.lo==z.value &&                 \
           v.value.hi==0 && v.overflow==z.overflow);++checks;   \
} while(0)
#define CHECK_DIVMOD(W,T) do {                                  \
    foamc_i##W##_division q={0,0}; foamc_div_result p;                \
    foamc_status s1=foamc_i##W##_div((T)a,(T)b,sg,&q);               \
    foamc_status s2=foamc_integer_div(foamc_make(a,0),foamc_make(b,0),      \
                                    W,sg,&p);                  \
    assert(s1==s2);++checks;                                    \
    if(s1==FOAMC_OK){assert(q.quotient==p.quotient.lo &&           \
                            q.remainder==p.remainder.lo);      \
                    ++checks;}                                  \
    {T x=0;foamc_bits128 y;                                       \
    s1=foamc_i##W##_mod((T)a,(T)b,sg,&x);                        \
    s2=foamc_integer_mod(foamc_make(a,0),foamc_make(b,0),W,sg,&y);       \
    assert(s1==s2);++checks;                                    \
    if(s1==FOAMC_OK){assert(x==y.lo);++checks;}}                  \
} while(0)
#define RUN_WIDTH(W,T,SIGNBIT,MAXBITS) do {                      \
    const T special[]={0,1,2,3,7,(T)(MAXBITS),                 \
       (T)(SIGNBIT),(T)((SIGNBIT)-1),(T)((SIGNBIT)+1),         \
       (T)(MAXBITS-1),(T)0x5555555555555555ULL,               \
       (T)0xaaaaaaaaaaaaaaaaULL};                              \
    for(unsigned k=0;k<24000;++k){                              \
       T a=(k<12*12)?special[k/12]:(T)rng();                    \
       T b=(k<12*12)?special[k%12]:(T)rng();                    \
       for(int signedness=0;signedness<=1;++signedness){        \
          foamc_signedness sg=(foamc_signedness)signedness;           \
          for(int mm=0;mm<=2;++mm){                             \
            foamc_arithmetic_mode mode=(foamc_arithmetic_mode)mm;     \
            CHECK_RES(W,add,foamc_i##W##_add(a,b,sg,mode));        \
            CHECK_RES(W,sub,foamc_i##W##_sub(a,b,sg,mode));        \
            CHECK_RES(W,mul,foamc_i##W##_mul(a,b,sg,mode));        \
            if(sg==FOAMC_SIGNED||mode==FOAMC_WRAP){                   \
                CHECK_UN(W,neg,foamc_i##W##_neg(a,sg,mode));       \
            }                                                   \
            CHECK_UN(W,abs,foamc_i##W##_abs(a,sg,mode));           \
          }                                                     \
          CHECK_DIVMOD(W,T);                                    \
          assert(foamc_i##W##_cmp(a,b,sg)==                        \
              foamc_compare(foamc_make(a,0),foamc_make(b,0),W,sg));     \
          ++checks;                                             \
          for(unsigned sh=0;sh<=W+1;sh+=11) {                   \
              assert(foamc_i##W##_sar(a,sh)==                     \
                   foamc_sar(foamc_make(a,0),sh,W).lo);++checks;       \
              assert(foamc_i##W##_shr(a,sh)==                     \
                   foamc_shr(foamc_make(a,0),sh,W).lo);++checks;       \
              assert(foamc_i##W##_shl(a,sh)==                     \
                   foamc_shl(foamc_make(a,0),sh,W).lo);++checks;       \
              assert(foamc_i##W##_rotl(a,sh)==                    \
                   foamc_rotl(foamc_make(a,0),sh,W).lo);++checks;      \
              assert(foamc_i##W##_rotr(a,sh)==                    \
                   foamc_rotr(foamc_make(a,0),sh,W).lo);++checks;      \
          }                                                     \
       }                                                        \
    }                                                            \
} while(0)
int main(void){
    RUN_WIDTH(32,uint32_t,UINT32_C(0x80000000),UINT32_MAX);
    RUN_WIDTH(64,uint64_t,UINT64_C(0x8000000000000000),UINT64_MAX);
    /* The interpreter must not execute integer arithmetic in storage widths. */
    for(unsigned width=1;width<=16;width*=2){
        foamc_request r={FOAMC_OP_ADD,width,FOAMC_SIGNED,FOAMC_WRAP,0,0,0};
        foamc_value args[3];foamc_result out;
        args[0].bits=foamc_make(1,0);args[1].bits=foamc_make(1,0);
        assert(foamc_eval(&r,args,2,&out)==FOAMC_UNSUPPORTED);++checks;
        r.op=FOAMC_OP_ADD_MOD;args[2].bits=foamc_make(3,0);
        assert(foamc_eval(&r,args,3,&out)==FOAMC_UNSUPPORTED);++checks;
    }
    /* The 32-bit double-word path is native 64-bit C99 arithmetic. */
    for(unsigned k=0;k<20000;++k){
        uint32_t a=(uint32_t)rng(),b=(uint32_t)rng(),d=(uint32_t)rng();
        uint64_t p=(uint64_t)a*b;
        foamc_word_pair m=foamc_i32_mulhilo(a,b);
        foamc_word_div_result q;
        assert(m.low==(uint32_t)p && m.high==p>>32);++checks;
        if(d){
            uint64_t n=((uint64_t)a<<32)|b;
            assert(foamc_i32_divhilo(a,b,d,&q)==FOAMC_OK);
            assert(q.low==(uint32_t)(n/d)&&q.high==(n/d)>>32&&q.remainder==n%d);
            ++checks;
        }
    }
    printf("PASS %llu width-32/64 inline/reference tests\n",(unsigned long long)checks);
    return 0;
}
