/* Independent radix arithmetic oracle, including the historical six-bit radix. */
#include <stdint.h>
#include <stdio.h>
#include <limits.h>
#ifdef __cplusplus
extern "C" {
#endif
void xxTimesDouble(unsigned long *,unsigned long *,unsigned long,unsigned long);
void xxDivideDouble(unsigned long *,unsigned long *,unsigned long *,unsigned long,unsigned long,unsigned long);
unsigned long xxModDouble(unsigned long,unsigned long,unsigned long);
void xxPlusStep(unsigned long *,unsigned long *,unsigned long,unsigned long,unsigned long);
void xxTimesStep(unsigned long *,unsigned long *,unsigned long,unsigned long,unsigned long,unsigned long);
#ifdef __cplusplus
}
#endif
__extension__ typedef unsigned __int128 wide;
static unsigned long checks;
#define CHECK(x) do {++checks;if(!(x)){fprintf(stderr,"FAIL line %d\n",__LINE__);return 1;}}while(0)
int main(void) {
#ifdef P2_REDUCED_RADIX
    const unsigned bits=6,radix=64,mask=63;
    for(unsigned a=0;a<radix;++a)for(unsigned b=0;b<radix;++b) {
        unsigned long h,l,qh,ql,r;
        xxTimesDouble(&h,&l,a,b);CHECK(h*radix+l==a*b && h<radix && l<radix);
        for(unsigned ci=0;ci<radix;ci+=ci?62:1) {
            xxPlusStep(&h,&l,a,b,ci);CHECK(h*radix+l==a+b+ci);
            for(unsigned c=0;c<radix;c+=c?62:1) {xxTimesStep(&h,&l,a,b,c,ci);CHECK(h*radix+l==a*b+c+ci);}
        }
        for(unsigned d=1;d<radix;++d) {
            uint64_t n=((uint64_t)a<<bits)|b;
            xxDivideDouble(&qh,&ql,&r,a,b,d);
            CHECK(((uint64_t)qh<<bits|ql)==n/d && r==n%d && qh<=mask && ql<=mask);
            CHECK(xxModDouble(a,b,d)==n%d);
        }
    }
#else
    uint64_t state=UINT64_C(0xA1D04692);
    for(unsigned i=0;i<20000;++i) {
        state^=state<<13;state^=state>>7;state^=state<<17;unsigned long a=(unsigned long)state;
        state^=state<<13;state^=state>>7;state^=state<<17;unsigned long b=(unsigned long)state;
        unsigned long h,l,qh,ql,r,d=b?b:1;wide n=((wide)a<<(CHAR_BIT*sizeof(unsigned long)))|b;
        xxTimesDouble(&h,&l,a,b);CHECK(((wide)h<<(CHAR_BIT*sizeof(unsigned long))|l)==(wide)a*b);
        xxDivideDouble(&qh,&ql,&r,a,b,d);CHECK(((wide)qh<<(CHAR_BIT*sizeof(unsigned long))|ql)==n/d && r==n%d);
        CHECK(xxModDouble(a,b,d)==n%d);
        xxDivideDouble(&qh,&ql,&r,a,b,1);CHECK(qh==a && ql==b && r==0);
        CHECK(xxModDouble(a,b,1)==0);
    }
#endif
    printf("PASS %lu\n",checks);return 0;
}
