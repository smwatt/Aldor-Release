#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "storage-code.c"
extern unsigned long storageCounts[32], storageBytes;
extern void storageReset(void);
static unsigned checks;
static void check(int ok) { if (!ok) { fprintf(stderr,"FAIL storage C check %u\n",checks+1); exit(1); } ++checks; }
static unsigned long allocations(void) { unsigned long n=0; for (int i=0;i<32;++i)n+=storageCounts[i]; return n; }
int main(void) {
    fiInitialiseFpu(); STORAGE_INIT(); STORAGE_INITIALIZE;
    const uintptr_t n=1024;
    FiWord a=storageNew((FiWord)n), b=storageNew((FiWord)n), c=storageNew((FiWord)n);
    for (uintptr_t i=0;i<n;++i) {
        storagePut(a,(FiWord)i,(FiWord)(UINTPTR_MAX-i));
        storagePut(b,(FiWord)i,(FiWord)i);
        storagePut(c,(FiWord)i,(FiWord)0);
    }
    check((uintptr_t)storageLength(a)==n);
    check((uintptr_t)storageGet(a,(FiWord)1)==UINTPTR_MAX-1);
    check((uintptr_t)storageDigit((FiWord)UINTPTR_MAX)==UINTPTR_MAX);
    check((uintptr_t)storageIndex((FiWord)(UINTPTR_MAX-1),(FiWord)1)==UINTPTR_MAX);
    check((uintptr_t)storageIndex((FiWord)9,(FiWord)(intptr_t)-5)==4);
    check((intptr_t)storageDifference((FiWord)4,(FiWord)9)==-5);
    FiWord aw=storageWhole(a), bw=storageWhole(b), cw=storageWhole(c);
    FiWord as=storageSlice(aw,(FiWord)3,(FiWord)(n-3));
    FiWord bs=storageSlice(bw,(FiWord)3,(FiWord)(n-3));
    FiWord cs=storageSlice(cw,(FiWord)3,(FiWord)(n-3));
    FiWord ar=storageReadOnly(as), br=storageReadOnly(bs);
    check(ar==as); check(br==bs);
    storageArrayKernel(a,b,c,(FiWord)3,(FiWord)(n-3));
    storageSpanKernel(ar,br,cs);
    storageViewKernel(a,b,c,(FiWord)3,(FiWord)(n-3));
    for(uintptr_t i=0;i<n;++i)
        check((uintptr_t)storageGet(c,(FiWord)i)==(i>=3&&i<n-3?UINTPTR_MAX-i:0));
    storageReset();
    FiWord fresh=storageNew((FiWord)n);
    check(storageCounts[CENSUS_TrailingArray]==1);
    check(allocations()==1); check(storageBytes==(n+1)*sizeof(FiWord));
    storageReset();
    FiWord zero=storageNew((FiWord)0);
    check(storageCounts[CENSUS_TrailingArray]==1); check(allocations()==1);
    check(storageBytes==sizeof(FiWord)); check((uintptr_t)storageLength(zero)==0);
    storageReset();
    FiWord whole=storageWhole(fresh);
#if STORAGE_OPTIMIZED
    check(storageCounts[CENSUS_Rec]==1); check(allocations()==1);
#endif
    storageReset();
    FiWord slice=storageSlice(whole,(FiWord)3,(FiWord)(n-3));
#if STORAGE_OPTIMIZED
    check(storageCounts[CENSUS_Rec]==1); check(allocations()==1);
#endif
    storageReset(); check(storageReadOnly(slice)==slice);
#if STORAGE_OPTIMIZED
    check(allocations()==0);
#endif
    const int calls=STORAGE_OPTIMIZED?100:1;
    storageReset();
    for(int k=0;k<calls;++k)storageArrayKernel(a,b,c,(FiWord)3,(FiWord)(n-3));
    unsigned long direct=allocations();
    storageReset();
    for(int k=0;k<calls;++k)storageSpanKernel(ar,br,cs);
    unsigned long spans=allocations();
    storageReset();
    for(int k=0;k<calls;++k)storageViewKernel(a,b,c,(FiWord)3,(FiWord)(n-3));
    unsigned long views=allocations();
#if STORAGE_OPTIMIZED
    check(direct==0); check(spans==0); check(views==0);
#endif
    printf("PASS storage C: %u; FAIL 0; SKIP 0\n",checks);
    printf("ALLOC generated-code direct=%lu spans=%lu local-views=%lu (%d calls)\n",direct,spans,views,calls);
    return 0;
}
