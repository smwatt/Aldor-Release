#include "scalars.c"
#include <assert.h>
#include <stdio.h>
#include <math.h>
int main(void) {
    unsigned n=0;
    fiInitialiseFpu();
    /* Legacy BoolAnd is bitwise at a noncanonical foreign ABI boundary. */
    uint64_t bools[]={0,1,2,UINT64_MAX};
    for(unsigned i=0;i<4;++i){assert(b416dBool(bools[i])==(bools[i]&1));++n;}
    for(unsigned a=0;a<2;++a)for(unsigned b=0;b<2;++b){assert(b416dBits1(a,b)==(a^b));++n;}
    for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b){assert(b416dBits2(a,b)==(a^b));++n;}
    for(unsigned a=0;a<16;++a)for(unsigned b=0;b<16;++b){assert(b416dBits4(a,b)==(a^b));++n;}
    int v[]={-32768,-32767,-1,0,1,32766,32767};
    for(unsigned a=0;a<7;++a)for(unsigned b=0;b<7;++b) {
        int sum=v[a]+v[b];unsigned valid=sum>=-32768&&sum<=32767;
        assert(b416dChecked((uint16_t)v[a],(uint16_t)v[b])==((valid?(uint16_t)sum:0)|(valid<<16)));++n;
        int sat=sum< -32768?-32768:sum>32767?32767:sum;
        assert(b416dSaturated((uint16_t)v[a],(uint16_t)v[b])==(uint16_t)sat);++n;
    }
    FiBits128 wa={UINT64_MAX,123},wb={1,456};
    FiBits128 wc=b416dWide(wa,wb);assert(wc.lo==(wa.lo^wb.lo)&&wc.hi==(wa.hi^wb.hi));++n;
    assert(b416dFloatFn(1.0f)==-1.0f);++n;
    assert(!signbit(b416dFloatFn(-0.0f)));++n;
    assert(b416dFunction(21)==42);++n;
    assert(b416dCompareFn(0,1)==UINT64_MAX);++n;
    assert(b416dCompareFn(1,0)==1);++n;
    assert(b416dNatW(UINT64_MAX,1)==0);++n;
    assert(b416dIntW(UINT64_C(0x7fffffffffffffff),1)==UINT64_C(0x8000000000000000));++n;
    assert(b416dFlo16()==UINT16_C(0x4000));++n;
    assert(b416dFlo32()==2.0f);++n;
    assert(b416dFlo64()==2.0);++n;
    FiBits128 f=b416dFlo128();assert(f.lo==0&&f.hi==UINT64_C(0x4000000000000000));++n;
    assert(b416dFloW()==2.0);++n;
    assert(b416dChar(0,0x10ffff)==1&&b416dChar(0x10ffff,0)==0);n+=2;
    double exceptional[]={0.0,-0.0,INFINITY,-INFINITY,NAN};
    for(unsigned i=0;i<5;++i){assert(isnan(b416dStrictQuot(exceptional[i])));++n;}
    assert(isnan(b416dFloatZero(INFINITY))&&isnan(b416dFloatZero(NAN)));n+=2;
    assert(signbit(b416dFloatZero(-1.0)));++n;
    assert(b416dStrictQuot(nextafter(0.0,1.0))==1.0);++n;
    assert(b416dFloatLT(NAN,1.0)==0&&b416dFloatLT(-INFINITY,INFINITY)==1);n+=2;
    printf("%u scalar checks passed\n",n);return 0;
}
