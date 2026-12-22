/* Instrument generated task code only; the installed runtime is unchanged. */
#include "foam_c.h"
#include <string.h>
unsigned long storageCounts[32], storageBytes, integerCalls[16];
unsigned long gcdLoopObjects,gcdLoopBytes;
void storageReset(void) { memset(storageCounts, 0, sizeof storageCounts); storageBytes=0; gcdLoopObjects=gcdLoopBytes=0; memset(integerCalls,0,sizeof integerCalls); }
double *storageAlloc(unsigned long n, int tag) {
    ++storageCounts[tag]; storageBytes+=n;
    return fi0Alloc(n,tag);
}
double *storageRecAlloc(unsigned long n, int tag) {
    ++storageCounts[tag]; storageBytes+=n;
    return fi0RecAlloc(n,tag);
}
/* PGC1.1 direct scalar allocation bypasses the older tagged fi0Alloc hook. */
double *storageScalarAlloc(unsigned long n) {
    ++storageCounts[CENSUS_ScalarStorage]; storageBytes+=n;
    return fi0AllocScalar(n);
}
FiClos storageClosMake(FiEnv env, FiProg prog) {
    ++storageCounts[CENSUS_Clos];
    return fiClosMakeFun(env,prog);
}
