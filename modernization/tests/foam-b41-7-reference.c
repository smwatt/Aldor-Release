/* B41.7 C reference only: the same base-2^64 algorithm as MiniBigInt addHeap.
 * Full-range unsigned inputs, no restrict, no stronger aliasing promises.
 * Inputs and output may alias at the same digit positions, as in the Aldor loop.
 * Result capacity is max(na,nb)+1. Count arithmetic is proved by the caller.
 */
#include <stddef.h>
#include <stdint.h>
uint64_t b417_reference(uint64_t *out,const uint64_t *a,size_t na,
                        const uint64_t *b,size_t nb) {
    if(na<nb){const uint64_t *t=a;a=b;b=t;size_t n=na;na=nb;nb=n;}
    uint64_t carry=0;size_t i=0;
    for(;i<nb;++i){
        uint64_t t=a[i]+b[i],c0=t<a[i];
        uint64_t u=t+carry,c1=u<t;
        out[i]=u;carry=c0+c1;
    }
    for(;i<na;++i){
        uint64_t x=a[i],u=x+carry;
        out[i]=u;carry=u<x;
    }
    out[na]=carry;return carry;
}
