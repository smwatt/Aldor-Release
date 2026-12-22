#include "foam_c.h"
#include <stdio.h>
static unsigned long generatedRequests;
static double *countedRec(unsigned long n, int code) {
    ++generatedRequests;
    return fi0RecAlloc(n, code);
}
#define fi0RecAlloc countedRec
#include "range.c"
#undef fi0RecAlloc
extern unsigned long stoBytesAlloc;
static int exercise(void) {
    const long ends[] = {-1, 0, 1, 17, 127};
    const long ranges[][3] = {{0, 20, 2}, {20, 0, -2}, {5, 2, 1}, {2, 5, -1}};
    unsigned i;
    for (i=0; i<sizeof(ends)/sizeof(ends[0]); ++i) {
        long n=ends[i], expected=n<0 ? 0 : n*(n+1)/2;
        if ((long) fiCall(FiWord, @SUM@, (FiWord)n) != expected) return 1;
    }
    for (i=0; i<sizeof(ranges)/sizeof(ranges[0]); ++i) {
        long a=ranges[i][0], b=ranges[i][1], step=ranges[i][2], j, expected=0;
        for (j=a; step>0 ? j<=b : j>=b; j+=step) expected+=j;
        if ((long) fiCall(FiWord, @STRIDE@, (FiWord)a, (FiWord)b, (FiWord)step) != expected) return 2;
    }
    return 0;
}
int main(void) {
    unsigned i;
    unsigned long start=stoBytesAlloc, initialized, warmed, before;
    fiInitialiseFpu(); INIT__0_range(); fiCall0(void, @INIT@);
    initialized=stoBytesAlloc-start;
    for (i=0; i<3; ++i) if (exercise()) return 3;
    warmed=stoBytesAlloc-start-initialized;
    generatedRequests=0; before=stoBytesAlloc;
    for (i=0; i<100; ++i) if (exercise()) return 4;
    if (@Q@ && (generatedRequests || stoBytesAlloc!=before)) {
        printf("RANGE ALLOCATION FAIL generated=%lu accounted=%lu\n", generatedRequests, stoBytesAlloc-before);
        return 5;
    }
    printf("RANGE PASS Q@LEVEL@ calls=900 init=%lu warmup=%lu generated=%lu accounted=%lu\n",
           initialized, warmed, generatedRequests, stoBytesAlloc-before);
    return 0;
}
