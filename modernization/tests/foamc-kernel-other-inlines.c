/* Independent equality checks against the original generic implementation.
 * Arithmetic/computation widths are tested separately; all BitsN widths have logic.
 */
#include "foamc_adapter.h"
#include "foamc_dispatch.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
static uint64_t state=UINT64_C(0x6382fa16d89c457b);
static unsigned long long checks=0;
static uint64_t rng(void) {state^=state<<13;state^=state>>7;state^=state<<17;return state;}
#define VERIFY(p) do{++checks;if(!(p)){fprintf(stderr,"FAILED line %d, check %llu\n",__LINE__,checks);exit(2);}}while(0)
static int eq(foamc_bits128 a,foamc_bits128 b){return a.lo==b.lo && a.hi==b.hi;}
static foamc_bits128 bywidth(unsigned w,uint64_t x,uint64_t y){foamc_bits128 r={x,y};return foamc_normalize(r,w);}
static void bits_case(unsigned w,foamc_bits128 x,foamc_bits128 y,unsigned count){
    foamc_bits128 f,g;foamc_status s;
    x=foamc_normalize(x,w);y=foamc_normalize(y,w);
    if(w<=64){
#define CHECK2(NAME, REF) VERIFY(foamc_bword_##NAME(x.lo,y.lo,w)==(REF).lo)
#define CHECK1(NAME, REF) VERIFY(foamc_bword_##NAME(x.lo,w)==(REF).lo)
        CHECK2(and,foamc_bit_and(x,y,w));CHECK2(or,foamc_bit_or(x,y,w));
        CHECK2(xor,foamc_bit_xor(x,y,w));CHECK2(andnot,foamc_bit_and(x,foamc_bit_not(y,w),w));
        CHECK2(ornot,foamc_bit_or(x,foamc_bit_not(y,w),w));
        CHECK2(nand,foamc_bit_not(foamc_bit_and(x,y,w),w));
        CHECK2(nor,foamc_bit_not(foamc_bit_or(x,y,w),w));
        CHECK2(xnor,foamc_bit_not(foamc_bit_xor(x,y,w),w));
        CHECK1(not,foamc_bit_not(x,w));
        VERIFY(foamc_bword_shl(x.lo,count,w)==foamc_shl(x,count,w).lo);
        VERIFY(foamc_bword_shr(x.lo,count,w)==foamc_shr(x,count,w).lo);
        VERIFY(foamc_bword_rotl(x.lo,count,w)==foamc_rotl(x,count,w).lo);
        VERIFY(foamc_bword_rotr(x.lo,count,w)==foamc_rotr(x,count,w).lo);
        VERIFY(foamc_bword_reverse1(x.lo,w)==foamc_reverse_bits(x,w).lo);
        VERIFY(foamc_bword_popcount(x.lo)==foamc_popcount(x,w));
        VERIFY(foamc_bword_clz(x.lo,w)==foamc_clz(x,w));
        VERIFY(foamc_bword_ctz(x.lo,w)==foamc_ctz(x,w));
        if(w>=8){
            s=foamc_reverse_bytes(x,w,&g);VERIFY(s==FOAMC_OK);
            VERIFY(foamc_bword_reverse8(x.lo,w)==g.lo);
        }
#undef CHECK2
#undef CHECK1
    } else {
#define CHECK2(NAME,REF) VERIFY(eq(foamc_b128_##NAME(x,y),REF))
        CHECK2(and,foamc_bit_and(x,y,w));CHECK2(or,foamc_bit_or(x,y,w));
        CHECK2(xor,foamc_bit_xor(x,y,w));CHECK2(andnot,foamc_bit_and(x,foamc_bit_not(y,w),w));
        CHECK2(ornot,foamc_bit_or(x,foamc_bit_not(y,w),w));
        CHECK2(nand,foamc_bit_not(foamc_bit_and(x,y,w),w));
        CHECK2(nor,foamc_bit_not(foamc_bit_or(x,y,w),w));
        CHECK2(xnor,foamc_bit_not(foamc_bit_xor(x,y,w),w));
#undef CHECK2
        VERIFY(eq(foamc_b128_not(x),foamc_bit_not(x,w)));
        VERIFY(eq(foamc_b128_shl(x,count),foamc_shl(x,count,w)));
        VERIFY(eq(foamc_b128_shr(x,count),foamc_shr(x,count,w)));
        VERIFY(eq(foamc_b128_rotl(x,count),foamc_rotl(x,count,w)));
        VERIFY(eq(foamc_b128_rotr(x,count),foamc_rotr(x,count,w)));
        VERIFY(eq(foamc_b128_reverse1(x),foamc_reverse_bits(x,w)));
        s=foamc_reverse_bytes(x,w,&f);VERIFY(s==FOAMC_OK);
        VERIFY(eq(foamc_b128_reverse8(x),f));
        VERIFY(foamc_b128_popcount(x)==foamc_popcount(x,w));
        VERIFY(foamc_b128_clz(x)==foamc_clz(x,w));
        VERIFY(foamc_b128_ctz(x)==foamc_ctz(x,w));
    }
}
static void interpreter_count_boundaries(void) {
    /* Rotation by width+1 is rotation by one, not rotation by zero.
     * A large hi limb of the count is immaterial for 2^k widths <=128. */
    const unsigned widths[]={1,2,4,8,16,32,64,128};
    unsigned i;
    for(i=0;i<8;++i) {
        unsigned w=widths[i];
        foamc_bits128 input=bywidth(w,UINT64_C(0x9a3fc081ade26975),UINT64_C(0x46f15bac728dde31));
        foamc_value v[2]; foamc_result o;
        foamc_request r={FOAMC_OP_ROTL,w,FOAMC_UNSIGNED,FOAMC_WRAP,0,0,0};
        memset(v,0,sizeof(v));v[0].bits=input;
        v[1].bits=foamc_make((uint64_t)w+1,UINT64_C(0x1));
        VERIFY(foamc_eval(&r,v,2,&o)==FOAMC_OK);
        VERIFY(eq(o.values[0].bits,foamc_rotl(input,1,w)));
        r.op=FOAMC_OP_ROTR;
        VERIFY(foamc_eval(&r,v,2,&o)==FOAMC_OK);
        VERIFY(eq(o.values[0].bits,foamc_rotr(input,1,w)));
    }
}
static void scalar_exports(void){
    unsigned i;
    VERIFY(foamc_i32_to_nat_sat(UINT32_C(0xffffffff))==0);
    VERIFY(foamc_i64_to_nat_sat(UINT64_C(0xffffffffffffffff))==0);
    VERIFY(foamc_n32_to_int_sat(UINT32_MAX)==INT32_MAX);
    VERIFY(foamc_n64_to_int_sat(UINT64_MAX)==INT64_MAX);
    for(i=0;i<20000;++i){
        uint32_t k=(uint32_t)rng();uint64_t l=rng();
        foamc_bits128 out;
        VERIFY(foamc_int_to_nat_sat(foamc_make(k,0),32,&out)==FOAMC_OK);
        VERIFY(out.lo==foamc_i32_to_nat_sat(k));
        VERIFY(foamc_nat_to_int_sat(foamc_make(k,0),32,&out)==FOAMC_OK);
        VERIFY(out.lo==foamc_n32_to_int_sat(k));
        VERIFY(foamc_int_to_nat_sat(foamc_make(l,0),64,&out)==FOAMC_OK);
        VERIFY(out.lo==foamc_i64_to_nat_sat(l));
        VERIFY(foamc_nat_to_int_sat(foamc_make(l,0),64,&out)==FOAMC_OK);
        VERIFY(out.lo==foamc_n64_to_int_sat(l));
        VERIFY(foamc_f32_bits(foamc_f32_from_bits(k))==k);
        VERIFY(foamc_f64_bits(foamc_f64_from_bits(l))==l);
        /* Conversion helpers work for all bit patterns; ordinary arithmetic
         * comparisons use finite values to avoid NaN payload non-equivalence. */
        float f=(float)(int32_t)(k>>4),g=(float)(int32_t)(l>>33);
        double h=(double)(int64_t)l,j=(double)(int32_t)k;
        VERIFY(foamc_f32_add(f,g)==f+g);
        VERIFY(foamc_f32_sub(f,g)==f-g);
        VERIFY(foamc_f32_mul(f,g)==f*g);
        VERIFY(foamc_f32_fma(f,g,0.125f)==foamc_float32_muladd(f,g,0.125f));
        VERIFY(foamc_f64_fma(h,j,0.125)==foamc_float64_muladd(h,j,0.125));
        VERIFY(foamc_f32_next(f)==foamc_float32_next(f));
        VERIFY(foamc_f64_prev(h)==foamc_float64_prev(h));
        int a,b;VERIFY(foamc_f32_cmp(f,g,&a)==foamc_float32_compare(f,g,&b) && a==b);
        VERIFY(foamc_f64_cmp(h,j,&a)==foamc_float64_compare(h,j,&b) && a==b);
        uint32_t c=(uint32_t)(rng()%UINT32_C(0x110100)),p=0,q=0;
        VERIFY(foamc_char32_valid(c)==foamc_char_valid(c));
        VERIFY(foamc_char32_next(c,&p)==foamc_char_next(c,&q));
        if(foamc_char32_next(c,&p)==FOAMC_OK)VERIFY(p==q);
        VERIFY(foamc_char32_prev(c,&p)==foamc_char_prev(c,&q));
        if(foamc_char32_prev(c,&p)==FOAMC_OK)VERIFY(p==q);
    }
}
int main(void){
    const unsigned widths[]={1,2,4,8,16,32,64,128};
    const unsigned counts[]={0,1,2,3,4,7,8,15,16,31,32,63,64,65,127,128,129,255};
    unsigned i,j,k;
    for(i=0;i<8;++i){
        unsigned w=widths[i];
        for(j=0;j<10000;++j){
            foamc_bits128 a=bywidth(w,rng(),rng()),b=bywidth(w,rng(),rng());
            bits_case(w,a,b,counts[j%(sizeof(counts)/sizeof(counts[0]))]);
            if((j%41)==0)for(k=0;k<sizeof(counts)/sizeof(counts[0]);++k)
                bits_case(w,a,b,counts[k]);
        }
    }
    scalar_exports();
    interpreter_count_boundaries();
    printf("PASS %llu noninteger inline differential checks\n",checks);
    return 0;
}
