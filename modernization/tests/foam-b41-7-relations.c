/* B41.7: full-range unsigned relations through separately compiled Aldor. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define DECL(W,O) extern uint8_t b417Nat##W##O(uint##W##_t,uint##W##_t);
#define ALL(W) DECL(W,EQ) DECL(W,NE) DECL(W,LT) DECL(W,LE) DECL(W,GT) DECL(W,GE)
ALL(16) ALL(32) ALL(64)
static unsigned checks;
#define CHECK(W,O,COP) do { unsigned got=b417Nat##W##O(a,b); \
    if(got!=(unsigned)(a COP b)) abort(); ++checks; } while(0)
#define TEST(W) do { uint##W##_t a=(uint##W##_t)values[i],b=(uint##W##_t)values[j]; \
    CHECK(W,EQ,==);CHECK(W,NE,!=);CHECK(W,LT,<);CHECK(W,LE,<=);CHECK(W,GT,>);CHECK(W,GE,>=); } while(0)
extern void fiInitialiseFpu(void);
int main(void) {
    const uint64_t values[]={0,1,2,UINT16_MAX/2,UINT16_MAX/2+1,UINT16_MAX,
        UINT32_MAX/2,UINT32_MAX/2+1,UINT32_MAX,UINT64_MAX/2,
        UINT64_MAX/2+1,UINT64_MAX-1,UINT64_MAX};
    fiInitialiseFpu();
    for(unsigned i=0;i<sizeof(values)/sizeof(*values);++i)
        for(unsigned j=0;j<sizeof(values)/sizeof(*values);++j){TEST(16);TEST(32);TEST(64);}
    printf("%u unsigned relation checks passed\n",checks);
    return 0;
}
