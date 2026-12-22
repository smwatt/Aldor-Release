// B41.6b — Run the real CSE pass independently of scalar lowering/inlining.
#include "axltop.h"
#include "compcfg.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "of_comex.h"
#include "of_deadv.h"
#include "dflow.h"
#include "flog.h"
#include <cstdio>
#include <cstdlib>

// Compile the actual pass with a test-only dataflow boundary. Unreachable
// input sets are deliberately unspecified by dflowFwdIterate; poison them
// deterministically instead of relying on allocator contents or PATH length.
static int poisonInput = -1;
static bool poisonedBlock = false;
static int cseTestDflow(FlowGraph, DFlowType, int, int *, DFlowInitFun);
#define dflowFwdIterate cseTestDflow
#include "of_comex.cpp"
#undef dflowFwdIterate

static int cseTestDflow(FlowGraph graph, DFlowType type, int cutoff,
                       int *count, DFlowInitFun init) {
    int result = dflowFwdIterate(graph, type, cutoff, count, init);
    if (poisonInput < 0) return result;
    for (int i = 0; i < flogBlockC(graph); ++i) {
        BBlock block = flogBlock(graph, i);
        if (!block || bbEntryC(block) || block->isblock0) continue;
        poisonedBlock = true;
        bitvClearAll(bbBitvClass(block), dfFwdIn(block));
        if (poisonInput)
            for (int j = 0; j < cseProgInfo.numExps; ++j)
                bitvSet(bbBitvClass(block), dfFwdIn(block), j);
    }
    return result;
}

int main(int argc, char **argv) {
    if (argc != 3 && argc != 4) return 2;
    if (argc == 4) poisonInput = std::atoi(argv[3]);
    osInit(); dbInit(); sxiInit(); foamInit(); dvInit(); optSetInit();
    compCfgInit(std::getenv("ALDORROOT"));
    FILE *f = std::fopen(argv[1], "r");
    if (!f) return 2;
    Foam unit = foamRdSExpr(f, nullptr, nullptr);
    std::fclose(f);
    if (!foamAudit(unit)) return 3;
    foamIter(unit->foamUnit.defs, arg, {
        Foam p = (*arg)->foamDef.rhs;
        if (foamTag(p) == FOAM_Prog) {
            foamOptInfo(p) = inlInfoNew(nullptr, p, nullptr, false);
            optSetCsePending(p);
        }
    });
    cseUnit(unit);
    if (!foamAudit(unit)) return 4;
    if (poisonInput >= 0 && !poisonedBlock) return 5;
    f = std::fopen(argv[2], "w");
    if (!f) return 2;
    foamWrSExpr(f, unit, 0);
    std::fclose(f);
    return 0;
}
