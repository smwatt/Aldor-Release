/* B41.6d paired primitive-loop control; startup is warmed separately. */
#include "foam_c.h"
#include <assert.h>
#include <inttypes.h>
#include <stdio.h>
#include <time.h>
extern uint64_t b416dDigits(uint64_t),b416dRaw(uint64_t);
/* Unused FFI hooks needed by the separately compiled MiniBigInt test client. */
uint64_t inputDigit(uint64_t a,uint64_t b){(void)a;(void)b;return 0;}
void outputSize(FiBool a,uint64_t b){(void)a;(void)b;}
void outputDigit(uint64_t a,uint64_t b){(void)a;(void)b;}
static volatile uint64_t sink;
static double measure(uint64_t (*f)(uint64_t)) {
    clock_t start=clock();
    for(unsigned i=0;i<300;++i)sink=f(8191+i%3);
    return (double)(clock()-start)/CLOCKS_PER_SEC;
}
int main(void){
    fiInitialiseFpu();
    assert(b416dDigits(1000)==b416dRaw(1000));
    for(unsigned i=0;i<9;++i){
        double raw,wrapped;
        if(i%2){wrapped=measure(b416dDigits);raw=measure(b416dRaw);}
        else {raw=measure(b416dRaw);wrapped=measure(b416dDigits);}
        printf("PAIR %.9f %.9f\n",raw,wrapped);
    }
    return 0;
}
