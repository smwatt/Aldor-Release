// Real collector callbacks; no runtime operation is replaced.
#include "axltop.h"
#include "compcfg.h"
#include "fint.h"
#include "foam_c.h"
#include <cstdio>
#include <cstring>
extern String compRootDir;
extern "C" { extern FiClos NATIVE_PROBE; int INIT__0_smoke(void); }
static void **rootNode;
static int calls;
static int trace(void **lo, void **hi) {
    if (hi <= lo) return 0;
    ++calls;
    // Only a real collector tracing phase may call this operation.
    return fiStoMarkObject(lo[0]);
}
int main(int argc, char **argv) {
    if (argc != 2) return 64;
    osInit(); compRootDir = osGetEnv("ALDORROOT"); compInit();
    // The collector stores five-bit object codes. The compiler uses0..27;
    // these reserved test codes match the original gc0 convention.
    fiStoNewObject(29, 1); fiStoNewObject(30, 0); fiStoNewObject(31, 1);
    FiClos probe = nullptr;
    bool interpreted = !std::strcmp(argv[1], "interpreter");
    if (interpreted) {
        fintBridgePrepare(); fintFile(FileName::parse("smoke.ao"));
        fintBridgeSetActive(1); probe = fintBridgeMakeClosure((char *)"probe");
        if (!probe) return 2;
        using Entry = FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
        ((Entry)probe->prog->fcall)(probe->env, (FiWord)&trace, 0, 0);
    }
    else if (!std::strcmp(argv[1], "compiled")) {
        INIT__0_smoke(); fiCCall1(void, NATIVE_PROBE, (FiWord)&trace);
    }
    else fiStoCTracer(31, (FiWord)&trace);
    stoRootRegion((void *)&rootNode, (void *)(&rootNode + 1));
    rootNode = (void **)stoAlloc(29, 2*sizeof(void *));
    void *original = rootNode;
    if ((void *)fiStoRecode(rootNode,31) != original || stoCode(rootNode) != 31) return 3;
    rootNode[0] = stoAlloc(30,sizeof(FiWord)); *(FiWord *)rootNode[0] = 42;
    rootNode[1] = nullptr;
    if (!fiStoInHeap(rootNode) || fiStoIsWritable(rootNode) != POINTER_IS_VALID) return 4;
    fiStoForceGC();
    if (!calls || *(FiWord *)rootNode[0] != 42) return 5;
    int previous = calls;
    // A null C callback clears only the C registration.
    if (interpreted) {
        using Entry = FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
        ((Entry)probe->prog->fcall)(probe->env,0,0,0);
    }
    else if (!std::strcmp(argv[1], "compiled")) fiCCall1(void,NATIVE_PROBE,(FiWord)0);
    else fiStoCTracer(31,0);
    fiStoForceGC();
    if (calls != previous || *(FiWord *)rootNode[0] != 42) return 6;
    if (fiStoShowArgs((FiPtr)"") != 0) return 7;
    fiStoShow(0);
    std::puts("GC context PASS");
    return 0;
}
