/* B41.7 — independent full-width Chain64 oracle and unchanged external ABI. */
#include "foamc_core.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
static uint64_t state=UINT64_C(0xb41764917);
static unsigned checks;
static uint64_t random_word(void) {
    state^=state<<13; state^=state>>7; state^=state<<17; return state;
}
static void test(uint64_t a,uint64_t b,uint64_t c) {
    __uint128_t sum=(__uint128_t)a+b+c;
    __uint128_t need=(__uint128_t)b+c;
    __uint128_t borrow=need>a ? (need-a+UINT64_MAX)>>64 : 0;
    uint64_t low=(uint64_t)((__uint128_t)a-need);
    foamc_word_pair x=foamc_word_addstep_value(a,b,c);
    foamc_word_pair y=foamc_word_addstep(a,b,c);
    assert(x.low==(uint64_t)sum);assert(x.high==(uint64_t)(sum>>64));
    assert(x.low==y.low&&x.high==y.high);checks+=3;
    x=foamc_word_substep_value(a,b,c);y=foamc_word_substep(a,b,c);
    assert(x.low==low);assert(x.high==(uint64_t)borrow);
    assert(x.low==y.low&&x.high==y.high);checks+=3;
}
int main(void) {
    const uint64_t edge[]={0,1,2,UINT32_MAX,UINT64_C(1)<<32,
        (UINT64_C(1)<<63)-1,UINT64_C(1)<<63,UINT64_MAX-1,UINT64_MAX};
    for(unsigned a=0;a<9;a++)for(unsigned b=0;b<9;b++)for(unsigned c=0;c<9;c++)
        test(edge[a],edge[b],edge[c]);
    for(unsigned i=0;i<20000;i++){uint64_t a=random_word(),b=random_word(),c=random_word();test(a,b,c);}
    assert(foamc_word_addstep_value(UINT64_MAX,UINT64_MAX,UINT64_MAX).high==2);
    assert(foamc_word_substep_value(0,UINT64_MAX,UINT64_MAX).high==2);checks+=2;
    printf("%u Chain64 checks passed\n",checks);return 0;
}
