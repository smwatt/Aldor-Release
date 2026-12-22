/* B41.7a: same public Aldor client, independently supplied Python oracle.
 * The GMP profile explicitly releases each uniquely returned handle. */
#include "foam_c.h"
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
extern FiWord b7IntegerMake(uint64_t),b7IntegerAdd(FiWord,FiWord),b7IntegerMul(FiWord,FiWord);
extern FiWord b7IntegerRepeatAdd(uint64_t,FiWord,FiWord),b7IntegerRepeatMul(uint64_t,FiWord,FiWord);
extern FiBool b7IntegerProviderReady(void);
#ifdef GMP_PROVIDER
extern int b7GmpEqualsDecimal(FiPtr,const char*);
extern void b7GmpRelease(FiPtr);
extern unsigned long b7GmpLiveHandles(void);
#else
extern uint64_t b417Count(FiBox),b417Digit(FiBox,uint64_t);
extern FiBool b417Neg(FiBox);
#endif
static size_t checks;
static void require(int good){if(!good){fprintf(stderr,"provider mismatch at check %zu\n",checks);abort();}++checks;}
static FiWord tests(void){
    fiInitialiseFpu();require(b7IntegerProviderReady());
#ifdef GMP_PROVIDER
    require(fiHostHasGmpProvider());
    require(b7GmpLiveHandles()==0);
#else
    require(!fiHostHasGmpProvider());
#endif
    size_t n;if(scanf("%zu",&n)!=1)abort();
    /* Managed Word slots keep portable Box values visible to the collector. */
    FiWord *values=fiArrNew_Word(n);char **expected=calloc(n,sizeof(*expected));
    if(!values||!expected)abort();
    for(size_t i=0;i<n;++i){
        unsigned op,sign;uint64_t a,b;size_t nd;
        if(scanf("%u%"SCNx64"%"SCNx64"%u%zu",&op,&a,&b,&sign,&nd)!=5)abort();
        uint64_t *ds=malloc((nd+1)*sizeof(*ds));if(!ds)abort();
        for(size_t j=0;j<nd;++j)if(scanf("%"SCNx64,ds+j)!=1)abort();
        expected[i]=malloc(4096);if(!expected[i]||scanf("%4095s",expected[i])!=1)abort();
        require(op==0||(a<i&&b<i));
        values[i]=op==0?b7IntegerMake(a):op==1?b7IntegerAdd(values[a],values[b]):b7IntegerMul(values[a],values[b]);
#ifdef GMP_PROVIDER
        require(b7GmpEqualsDecimal((FiPtr)values[i],expected[i]));
        if(op){require(b7GmpEqualsDecimal((FiPtr)values[a],expected[a]));require(b7GmpEqualsDecimal((FiPtr)values[b],expected[b]));}
#else
        if(i%11==0)fiStoForceGC();
        require(b417Count((FiBox)values[i])==nd);require(b417Neg((FiBox)values[i])==sign);
        for(size_t j=0;j<nd;++j)require(b417Digit((FiBox)values[i],j)==ds[j]);
#endif
        free(ds);
    }
#ifndef GMP_PROVIDER
    FiWord seven=b7IntegerMake(7),three=b7IntegerMake(3);
    FiWord sum=b7IntegerRepeatAdd(13,seven,three),product=b7IntegerRepeatMul(5,seven,three);
    require(b417Count((FiBox)sum)==1&&b417Digit((FiBox)sum,0)==46);
    require(b417Count((FiBox)product)==1&&b417Digit((FiBox)product,0)==1701);
#endif
#ifdef GMP_PROVIDER
    for(size_t i=0;i<n;++i)b7GmpRelease((FiPtr)values[i]);
    require(b7GmpLiveHandles()==0);
#endif
    for(size_t i=0;i<n;++i)free(expected[i]);free(expected);
    printf("%zu provider checks passed\n",checks);return 0;
}
int main(void){FiBool flag;FiWord result,exception;fiBlock(flag,result,exception,tests());
    if(!flag){fiUnhandledException(exception);return 2;}return 0;}
