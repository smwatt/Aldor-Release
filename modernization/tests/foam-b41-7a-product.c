/* B41.7a: independent full-range product/addend oracle, native and fallback. */
#include "foamc_core.h"
#include <assert.h>
#include <stdio.h>
static uint64_t state=41764917;
static unsigned checks;
static uint64_t random_digit(void){state^=state<<13;state^=state>>7;state^=state<<17;return state;}
static void test(uint64_t a,uint64_t b,uint64_t c,uint64_t cin){
    __uint128_t product=(__uint128_t)b*c,sum=product+a+cin;
    foamc_word_pair p=foamc_word_mul_value(b,c),q=foamc_word_mul(b,c);
    assert(p.low==(uint64_t)product&&p.high==(uint64_t)(product>>64));
    assert(p.low==q.low&&p.high==q.high);
    p=foamc_word_muladd_value(a,b,c,cin);q=foamc_word_muladd(a,b,c,cin);
    assert(p.low==(uint64_t)sum&&p.high==(uint64_t)(sum>>64));
    assert(p.low==q.low&&p.high==q.high);checks+=4;
}
int main(void){
    const uint64_t e[]={0,1,2,UINT32_MAX,UINT64_C(1)<<32,(UINT64_C(1)<<63)-1,UINT64_C(1)<<63,UINT64_MAX-1,UINT64_MAX};
    for(unsigned a=0;a<9;a++)for(unsigned b=0;b<9;b++)for(unsigned c=0;c<9;c++)for(unsigned d=0;d<9;d++)test(e[a],e[b],e[c],e[d]);
    for(unsigned i=0;i<20000;i++){uint64_t a=random_digit(),b=random_digit(),c=random_digit(),d=random_digit();test(a,b,c,d);}
    printf("%u product checks passed\n",checks);return 0;
}
