/* B41.7: real Aldor MiniBigInt; expectations generated independently in Python. */
#include "foam_c.h"
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
/* IntW's C ABI is its fixed-width unsigned carrier, not C signed arithmetic. */
extern FiBox b417Make(FiBool,uint64_t,FiArr),b417Small(uint64_t),b417Add(FiBox,FiBox);
extern uint64_t b417Count(FiBox),b417Digit(FiBox,uint64_t);
extern FiBool b417Neg(FiBox);
static unsigned long checks;
static void require(int ok){if(!ok){fprintf(stderr,"MiniBigInt mismatch after %lu checks\n",checks);abort();}++checks;}
static uint64_t *readDigits(size_t n){
    uint64_t *p=malloc((n+1)*sizeof(*p));if(!p)abort();
    for(size_t i=0;i<n;++i)if(scanf("%" SCNx64,p+i)!=1)abort();
    return p;
}
static void verify(FiBox a,int neg,size_t n,const uint64_t *digits){
    require(b417Count(a)==n);require(b417Neg(a)==(FiBool)neg);
    for(size_t i=0;i<n;++i)require(b417Digit(a,i)==digits[i]);
}
int main(void){
    fiInitialiseFpu();size_t cases;if(scanf("%zu",&cases)!=1)return 2;
    for(size_t c=0;c<cases;++c){
        int sa,sb,sr,alias;size_t na,nb,nr;
        if(scanf("%d%zu%d%zu%d%zu%d",&sa,&na,&sb,&nb,&sr,&nr,&alias)!=7)abort();
        uint64_t *a=readDigits(na),*b=readDigits(nb),*r=readDigits(nr);
        FiBox x=b417Make(sa,na,(FiArr)a),y=alias?x:b417Make(sb,nb,(FiArr)b);
        FiBox z=b417Add(x,y);
        if(c%7==0)fiStoForceGC();
        verify(z,sr,nr,r);verify(x,sa,na,a);verify(y,sb,nb,b);
        free(a);free(b);free(r);
    }
    /* Minimum IntW conversion does not use signed negation to obtain magnitude. */
    FiBox m=b417Small((uint64_t)INT64_MIN);uint64_t d=UINT64_C(1)<<63;
    verify(m,1,1,&d);
    printf("%lu long MiniBigInt checks passed\n",checks);return 0;
}
