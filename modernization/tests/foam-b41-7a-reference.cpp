// B41.7a reference derived from the supplied MultiplyClassical excerpt.
// The complete user's multiply.h was not available. No claim to execute it.
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <algorithm>
#include <utility>
struct AldorSpan {std::uintptr_t data;std::size_t start,count;};
struct DigitSpanRef {
    std::uint64_t *p;std::size_t n;
    DigitSpanRef subspan(std::size_t i,std::size_t size)const{return {p+i,size};}
    std::uint64_t setAddSMul(std::uint64_t x,DigitSpanRef y)const{
        std::uint64_t c=0;
        for(std::size_t j=0;j<n;++j){
            __uint128_t product=(__uint128_t)x*y.p[j];
            std::uint64_t lo=product,hi=product>>64,a=p[j],t=lo+a;
            hi+=t<lo;
            std::uint64_t u=t+c;hi+=u<t;p[j]=u;c=hi;
        }
        return c;
    }
    std::uint64_t addCarry(std::uint64_t c)const{
        for(std::size_t j=0;c&&j<n;++j){auto a=p[j];p[j]+=c;c=p[j]<a;}return c;
    }
};
static DigitSpanRef view(std::uintptr_t s){
    AldorSpan v;std::memcpy(&v,(const void*)s,sizeof v);
    return {(std::uint64_t*)v.data+1+v.start,v.count};
}
extern "C" std::uint64_t b417a_cpp_row(std::uintptr_t r,std::uint64_t x,std::uintptr_t y){return view(r).setAddSMul(x,view(y));}
/* Preserve the conventional wide-expression dependency-chain diagnostic. */
extern "C" std::uint64_t b417a_cpp_row_wide(std::uintptr_t rr,std::uint64_t x,std::uintptr_t yy){
    auto r=view(rr),y=view(yy);std::uint64_t c=0;
    for(std::size_t j=0;j<r.n;++j){__uint128_t t=(__uint128_t)x*y.p[j]+r.p[j]+c;r.p[j]=t;c=t>>64;}
    return c;
}
template<bool Augment>static std::uint64_t mul(DigitSpanRef r,DigitSpanRef x,DigitSpanRef y){
    if(x.n>y.n)std::swap(x,y);
    if constexpr(!Augment)std::fill(r.p,r.p+r.n,0);
    std::uint64_t overflow=0;
    for(std::size_t i=0;i<x.n;++i){
        auto row=r.subspan(i,y.n);
        auto c=row.setAddSMul(x.p[i],y);
        if constexpr(Augment)overflow+=r.subspan(i+y.n,r.n-i-y.n).addCarry(c);
        else r.p[i+y.n]=c;
    }
    return overflow;
}
extern "C" std::uint64_t b417a_cpp_mul(std::uintptr_t r,std::uintptr_t x,std::uintptr_t y,int augment){
    return augment?mul<true>(view(r),view(x),view(y)):mul<false>(view(r),view(x),view(y));
}
struct _FiEnv;
extern "C" void b417a_cpp_set(_FiEnv*,std::uintptr_t r,std::uintptr_t x,std::uintptr_t y){
    (void)mul<false>(view(r),view(x),view(y));
}
extern "C" std::uint64_t b417a_cpp_aug(_FiEnv*,std::uintptr_t r,std::uintptr_t x,std::uintptr_t y){
    return mul<true>(view(r),view(x),view(y));
}
extern "C" std::uintptr_t b417a_cpp_set_uniform(_FiEnv*,std::uintptr_t r,std::uintptr_t x,std::uintptr_t y){
    (void)mul<false>(view(r),view(x),view(y));return 0;
}
extern "C" std::uintptr_t b417a_cpp_aug_uniform(_FiEnv*,std::uintptr_t r,std::uintptr_t x,std::uintptr_t y){
    return mul<true>(view(r),view(x),view(y));
}
