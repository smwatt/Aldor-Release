/* B41.7a independent conventional C reference. Native64 profile, no restrict.
 * The mathematical intermediate is at most B^2-1, including both addends.
 * Span layout mirrors the tested managed Gar/Record layout. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
typedef struct { uintptr_t data; size_t start,count; } B417Span;
/* The caller's generated record has its own C struct identity. Read the wire
 * fields without assuming it is an lvalue of this reference's struct type. */
static B417Span view(uintptr_t s){B417Span v;memcpy(&v,(const void*)s,sizeof v);return v;}
static uint64_t *data(B417Span *s){return (uint64_t*)s->data+1+s->start;}
uint64_t b417a_c_row_wide(uintptr_t rr,uint64_t x,uintptr_t yy){
    B417Span rview=view(rr),yview=view(yy),*r=&rview,*y=&yview;
    uint64_t *rp=data(r),*yp=data(y),carry=0;
    for(size_t j=0;j<y->count;j++){
        __uint128_t t=(__uint128_t)x*yp[j]+rp[j]+carry;
        rp[j]=(uint64_t)t;carry=(uint64_t)(t>>64);
    }
    return carry;
}
/* Explicit carry form is the optimized C comparison, with the same alias
 * contract as Aldor. Keep the all-wide expression above as a diagnostic. */
static inline uint64_t add_row(uint64_t *rp,uint64_t x,uint64_t *yp,size_t n){
    uint64_t carry=0;
    for(size_t j=0;j<n;j++){
        __uint128_t product=(__uint128_t)x*yp[j];
        uint64_t lo=(uint64_t)product,hi=(uint64_t)(product>>64);
        uint64_t a=rp[j],t=lo+a;hi+=t<lo;
        uint64_t u=t+carry;hi+=u<t;
        rp[j]=u;carry=hi;
    }
    return carry;
}
uint64_t b417a_c_row(uintptr_t rr,uint64_t x,uintptr_t yy){
    B417Span r=view(rr),y=view(yy);
    return add_row(data(&r),x,data(&y),y.count);
}
uint64_t b417a_c_mul(uintptr_t rr,uintptr_t xx,uintptr_t yy,int augment){
    B417Span rview=view(rr),xview=view(xx),yview=view(yy);
    B417Span *r=&rview,*x=&xview,*y=&yview;
    if(x->count>y->count){B417Span*t=x;x=y;y=t;}
    uint64_t *rp=data(r),*xp=data(x),*yp=data(y),overflow=0;
    if(!augment)memset(rp,0,r->count*8);
    for(size_t i=0;i<x->count;i++){
        uint64_t c=add_row(rp+i,xp[i],yp,y->count);
        size_t j=i+y->count;
        if(!augment)rp[j]=c;
        else while(c&&j<r->count){uint64_t a=rp[j],s=a+c;rp[j++]=s;c=s<a;}
        if(augment)overflow+=c;
    }
    return overflow;
}
/* Match the actual Aldor typed closure entry, excluding Foreign initializer
 * guards from kernel comparisons. The environment is unused by this reference. */
struct _FiEnv;
void b417a_c_set(struct _FiEnv *env,uintptr_t r,uintptr_t x,uintptr_t y){
    (void)env;(void)b417a_c_mul(r,x,y,0);
}
uint64_t b417a_c_aug(struct _FiEnv *env,uintptr_t r,uintptr_t x,uintptr_t y){
    (void)env;return b417a_c_mul(r,x,y,1);
}
/* N3V2 uses a Word result, including a zero payload for an empty result. */
uintptr_t b417a_c_set_uniform(struct _FiEnv *env,uintptr_t r,uintptr_t x,uintptr_t y){
    (void)env;(void)b417a_c_mul(r,x,y,0);return 0;
}
uintptr_t b417a_c_aug_uniform(struct _FiEnv *env,uintptr_t r,uintptr_t x,uintptr_t y){
    (void)env;return (uintptr_t)b417a_c_mul(r,x,y,1);
}
