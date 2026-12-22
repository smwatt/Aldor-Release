// B41.4 — New Peephole Optimizer. Direct passes and normal-pipeline witness.
#include "axltop.h"
#include "compcfg.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "of_deadv.h"
#include "of_cfold.h"
#include "of_cfoldnew.h"
#include "of_peep.h"
#ifdef B41_4_NEW
#include "of_peepnew.h"
#endif
#include <cstdio>
#include <cstdlib>
#include <string>
#include <ctime>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <vector>
static void write(Foam u, const std::string &name) {
    FILE *f = std::fopen(name.c_str(), "w");
    foamWrSExpr(f, u, 0);
    std::fclose(f);
}
static int execute(int argc, char **argv) {
    if (argc != 7)
        return 2;
    optSetInit();
    // Keep this peephole differential independent of scalar emission defaults.
    optSetOptimization("no-scalar-emit");
    optSetOptimization("no-peep-new");
    std::string mode = argv[1];
    bool folder = mode.find("cfnew") != std::string::npos, peep = mode.find("pnew") != std::string::npos;
    optSetOptimization(argv[4]);
    optSetOptimization(folder ? "cfold-new" : "no-cfold-new");
#ifdef B41_4_NEW
    optSetOptimization(peep ? "peep-new" : "no-peep-new");
#endif
    if (mode == "options") {
#ifdef B41_4_NEW
        optSetInit();
        bool ok = optIsNewPeepholeWanted();
        optSetOptimization("all");
        ok &= optIsNewPeepholeWanted();
        optSetOptimization("peep-new");
        optSetOptimization("0");
        ok &= optIsNewPeepholeWanted();
        optSetOptimization("all");
        ok &= optIsNewPeepholeWanted();
        optSetOptimization("no-peep-new");
        ok &= !optIsNewPeepholeWanted();
        std::printf("OPTIONS %d\n", ok);
        return ok ? 0 : 5;
#else
        return 2;
#endif
    }
    FILE *in = std::fopen(argv[2], "r");
    if (!in)
        return 2;
    Foam u = foamRdSExpr(in, nullptr, nullptr);
    std::fclose(in);
    if (!foamAudit(u))
        return 3;
    foamIter(u->foamUnit.defs, arg, {
        auto p = (*arg)->foamDef.rhs;
        if (foamTag(p) == FOAM_Prog) {
            foamOptInfo(p) = inlInfoNew(nullptr, p, nullptr, false);
            optSetPeepPending(p);
            optSetCPropPending(p);
            optSetJFlowPending(p);
            optSetDeadvPending(p);
            optSetCastPending(p);
        }
    });
    unsigned width = std::strtoul(argv[5], nullptr, 10);
    aldor::scalar::Target target{width, width, true};
    auto start = std::clock();
    auto wall = std::chrono::steady_clock::now();
    auto bytes = stoBytesAlloc;
#ifdef B41_4_NEW
    PeepNewStats stats{};
#endif
    if (mode.find("pipeline") != std::string::npos)
        u = optimizeFoam(u, [](const char *s, Foam, void *) { std::printf("ENTER %s\n", s); });
    else {
        if (mode.find("fold") != std::string::npos) {
            if (folder)
                cfoldNewUnit(u, true, true, target);
            else
                cfoldUnit(u, true, true);
            write(u, std::string(argv[3]) + ".fold.fm");
        }
        unsigned repeat = std::strtoul(argv[6], nullptr, 10);
        for (unsigned i = 0; i < repeat; ++i) {
            foamIter(u->foamUnit.defs, arg, {
                auto p = (*arg)->foamDef.rhs;
                if (foamTag(p) == FOAM_Prog)
                    optSetPeepPending(p);
            });
#ifdef B41_4_NEW
            if (peep)
                peepNewUnit(u, mode.find("no-float") == std::string::npos, target, &stats);
            else
#endif
                peepUnit(u, true, folder ? &target : nullptr);
        }
    }
    std::printf("MEASURE %.9f %.9f %lu\n", double(std::clock() - start) / CLOCKS_PER_SEC,
                std::chrono::duration<double>(std::chrono::steady_clock::now() - wall).count(),
                (unsigned long)(stoBytesAlloc - bytes));
#ifdef B41_4_NEW
    std::printf("STATS %zu %zu %zu", stats.visited, stats.rewritten, stats.maxRootRewrites);
    for (auto n : stats.families)
        std::printf(" %zu", n);
    std::puts("");
    std::printf("TOTAL_FACTS %zu %zu\n", stats.totalQueries, stats.totalCachePeak);
#endif
    foamAuditSetAll();
    bool ok = foamAudit(u) && foamAuditAll(u, 0xffff);
    std::printf("AUDIT %d\n", ok);
    write(u, argv[3]);
    foamFree(u);
    return ok ? 0 : 4;
}

int main(int argc, char **argv) {
    osInit();
    dbInit();
    sxiInit();
    foamInit();
    dvInit();
    compCfgInit(std::getenv("ALDORROOT"));
    if (argc != 3 || std::string(argv[1]) != "batch")
        return execute(argc, argv);
    std::ifstream jobs(argv[2]);
    std::string line;
    unsigned index = 0;
    int failed = 0;
    while (std::getline(jobs, line)) {
        std::istringstream fields(line);
        std::vector<std::string> words{"driver"};
        std::string word;
        while (fields >> std::quoted(word))
            words.push_back(word);
        std::vector<char *> args;
        for (auto &s : words)
            args.push_back(s.data());
        std::printf("CASE_BEGIN %u\n", index);
        int result = execute(int(args.size()), args.data());
        std::printf("CASE_END %u %d\n", index++, result);
        failed |= result != 0;
    }
    return failed;
}
