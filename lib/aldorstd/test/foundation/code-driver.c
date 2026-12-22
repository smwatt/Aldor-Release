/* Allocation and generated-code inspection fixture. The scalar C types come from generated code. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "code.c"
extern unsigned long storageCounts[32],storageBytes,stoBytesAlloc;
extern void storageReset(void);
static volatile uint64_t sink;
static unsigned checks;
static void verify(int ok) {if(!ok){fprintf(stderr,"FAIL scalar native %u\n",checks+1);exit(1);}checks++;}
int main(void) {
    fiInitialiseFpu(); TASK_INIT(); TASK_INITIALIZE;
    FiBits128 x={13,UINT64_C(1)<<40}, y={17,UINT64_C(1)<<41},wide;
    for(unsigned i=0;i<1024;i++) {
        (void)as21Direct64(i,7);(void)as21Direct128(x,y);
        (void)as21Flo(1.5,2.5);(void)as21Generic64(i,3);
        (void)as21Generic128(x,y);
    }
    unsigned long before=stoBytesAlloc;
    (void)fi0RecAlloc(128,CENSUS_Rec);
    verify(stoBytesAlloc>before);
    const unsigned n=20000;
    for(unsigned op=0;op<5;op++) {
        storageReset();before=stoBytesAlloc;uint64_t value=0;
        for(unsigned i=0;i<n;i++) {
            switch(op) {
            case 0:value+=as21Direct64(i,7);break;
            case 1:wide=as21Direct128(x,y);value+=wide.lo+wide.hi;break;
            case 2:value+=(uint64_t)as21Flo(i,2.5);break;
            case 3:value+=as21Generic64(i,3);break;
            default:wide=as21Generic128(x,y);value+=wide.lo+wide.hi;break;
            }
        }
        unsigned long bytes=stoBytesAlloc-before,objects=0;
        for(unsigned i=0;i<32;i++)objects+=storageCounts[i];sink=value;
        printf("COST %u objects=%lu requested=%lu runtime=%lu\n",op,objects,storageBytes,bytes);
        if(op<3){verify(objects==0);verify(bytes==0);verify(storageBytes==0);}
        uint64_t expected=0;
        if(op==0)expected=(uint64_t)n*(n-1)/2+7*(uint64_t)n;
        else if(op==1)expected=((UINT64_C(3)<<40)+30)*n;
        else if(op==2)expected=(uint64_t)n*(n-1)/2+2*(uint64_t)n;
        else if(op==3)expected=(uint64_t)n*(n-1)*(2*(uint64_t)n-1)/6+3*(uint64_t)n;
        else {__uint128_t ref=((__uint128_t)x.hi<<64)|x.lo;ref=ref*ref+(((__uint128_t)y.hi<<64)|y.lo);expected=((uint64_t)ref+(uint64_t)(ref>>64))*n;}
        verify(value==expected);
    }
    wide=as21Direct128(x,y);verify(wide.lo==30);verify(wide.hi==(UINT64_C(3)<<40));
    wide=as21Generic128(x,y);
    __uint128_t reference=((__uint128_t)x.hi<<64)|x.lo;
    reference=reference*reference+(((__uint128_t)y.hi<<64)|y.lo);
    verify(wide.lo==(uint64_t)reference);verify(wide.hi==(uint64_t)(reference>>64));
    FiBits128 oneQuad={0,UINT64_C(0x3fff000000000000)},q;
    for(unsigned op=0;op<7;op++) {
        for(unsigned i=0;i<1024;i++) {
            (void)as22Narrow(i,7);(void)as22Unsigned(i,7);(void)as22Shift(i,1);
            (void)as22Rotate(x,64);(void)as22Half(0x3c00,0x4000);
            (void)as22Single(i,.5f);(void)as22Quad(oneQuad,oneQuad);
        }
        storageReset();before=stoBytesAlloc;uint64_t observed=0,expected=0;
        for(unsigned i=0;i<n;i++)switch(op) {
        case 0:observed+=as22Narrow(i,7);expected+=(i+7)&65535;break;
        case 1:observed+=as22Unsigned(i,7);expected+=i*7;break;
        case 2:observed+=as22Shift(i,1);expected+=(i<<1)&255;break;
        case 3:q=as22Rotate(x,64);observed+=q.lo+q.hi;expected+=x.lo+x.hi;break;
        case 4:observed+=as22Half(0x3c00,0x4000);expected+=0x4200;break;
        case 5:observed+=(uint64_t)as22Single(i,.5f);expected+=i;break;
        default:q=as22Quad(oneQuad,oneQuad);observed+=q.hi;expected+=UINT64_C(0x4000000000000000);break;
        }
        unsigned long bytes=stoBytesAlloc-before,objects=0;
        for(unsigned j=0;j<32;j++)objects+=storageCounts[j];sink=observed;
        verify(observed==expected);verify(bytes==0);verify(objects==0);verify(storageBytes==0);
        printf("SCALAR %u objects=%lu requested=%lu runtime=%lu\n",op,objects,storageBytes,bytes);
    }
    printf("PASS foundation native %u\n",checks);return 0;
}
