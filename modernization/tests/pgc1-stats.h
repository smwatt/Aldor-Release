/* Private diagnostic ABI, never installed or used by production products. */
#ifndef PGC1_STATS_H
#define PGC1_STATS_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct Pgc1Stats {
    uint64_t collections, allocatedBytes, sampledPeakManaged;
    uint64_t words1, words2, baseProbes, containingProbes, endpointProbes;
    uint64_t markedObjects, markedBytes, scalarObjects, scalarBytes;
    double rootEntryCpu, deferredMarkCpu, sweepCpu, wrapCpu;
    double shadowParentCpu, shadowChildCpu;
    uint64_t shadowCollections, shadowFailures, shadowMismatches;
    uint64_t nativeWords, registerWords, persistentWords, ordinaryBase, ordinaryInterior;
    uint64_t ordinaryEndpoint, boxBase, taggedOrdinary, bothValid, bothDistinct;
    uint64_t live1Objects, live1Bytes, live2Objects, live2Bytes;
    uint64_t exclusiveObjects, exclusiveBytes, exclusiveAccountedBytes;
    uint64_t exclusiveDirectObjects, exclusiveDirectBytes;
    uint64_t exclusiveTransitiveObjects, exclusiveTransitiveBytes;
    uint64_t peakExclusiveBytes;
} Pgc1Stats;
void pgc1StatsReset(void);
void pgc1StatsGet(Pgc1Stats *);
#ifdef __cplusplus
}
#endif
#endif
