#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <string>

extern "C" int INIT_NAME(void);
extern "C" FiClos COMPILED_MODULE_INIT;
extern "C" FiClos COMPILED_MAKE_COUNTER;
extern "C" FiClos COMPILED_MAKE_NESTED;
extern "C" FiClos COMPILED_APPLY;
extern "C" FiClos COMPILED_STORE;
extern String compRootDir;

using Uniform = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);
static FiWord call(FiClos c, FiWord a0 = 0, FiWord a1 = 0, FiWord a2 = 0)
{
        if (!c || !c->prog || !c->prog->fcall) std::abort();
        return ((Uniform)c->prog->fcall)(c->env, a0, a1, a2);
}

int main()
{
        osInit();
        compRootDir = osGetEnv("ALDORROOT");
        compInit();
        std::string root = compRootDir;
        arAddLibraryFile(strCopy((root + "/lib/libaxllib.al").c_str()));
        arAddLibraryFile(strCopy((root + "/lib/libaldor.al").c_str()));
        fintBridgePrepare();
        fintFile(FileName::parse("interpreted.ao"));
        FiClos iApply = fintBridgeMakeClosure((char *)"interpretedApply");
        if (!iApply) return 2;
        fintBridgeSetActive(1);
        if (INIT_NAME() != 0) return 3;
        ((void (*)(FiEnv))COMPILED_MODULE_INIT->prog->fun)(COMPILED_MODULE_INIT->env);
        FiClos cMaker = COMPILED_MAKE_COUNTER;
        FiClos cApply = COMPILED_APPLY;
        FiClos cStore = COMPILED_STORE;
        FiClos cCounter = NULL, cWrite = NULL, cReadOther = NULL, cWriteOther = NULL;
        ((void (*)(FiEnv, FiWord, FiClos *, FiClos *, FiClos *, FiClos *))cMaker->prog->fun)
                (cMaker->env, 100, &cCounter, &cWrite, &cReadOther, &cWriteOther);
        if (!cCounter || !cCounter->env) return 4;
        FiClos iRead = fintBridgeMakeClosureInEnv((char *)"read", cCounter->env);
        FiClos iWrite = fintBridgeMakeClosureInEnv((char *)"write", cCounter->env);
        FiClos iReadOther = fintBridgeMakeClosureInEnv((char *)"readOther", cCounter->env);
        FiClos iWriteOther = fintBridgeMakeClosureInEnv((char *)"writeOther", cCounter->env);
        if (!iRead || !iWrite || !iReadOther || !iWriteOther || !cWrite ||
            !cReadOther || !cWriteOther) {
                std::fprintf(stderr, "could not bind interpreted closures to compiled lexical chain\n");
                return 5;
        }
        FiWord a = call(iRead, 0);
        FiWord b = call(iWrite, 200);
        FiWord c = call(cCounter, 0);
        FiWord d = call(cWrite, 300);
        FiWord e = call(cApply, (FiWord)iWrite, 400);
        FiWord f = call(iApply, (FiWord)cCounter, 0);
        FiWord g = call(iWriteOther, 500);
        FiWord h = call(cReadOther, 0);
        FiWord j = call(cWriteOther, 600);
        FiWord k = call(iApply, (FiWord)cReadOther, 0);
        if (a != 100 || b != 200 || c != 200 || d != 300 || e != 400 || f != 400 ||
            g != 500 || h != 500 || j != 600 || k != 600) {
                std::fprintf(stderr, "shared cell sequence mismatch: %lu %lu %lu %lu %lu %lu %lu %lu %lu %lu\\n",
                             a,b,c,d,e,f,g,h,j,k);
                return 6;
        }
        FiClos cStored = (FiClos)call(cStore, (FiWord)cCounter, (FiWord)iWrite);
        if (!cStored || call(cStored, 700) != 700 || call(cCounter, 0) != 700)
                return 10;
        FiClos iStore = fintBridgeMakeClosure((char *)"storeRecord");
        if (!iStore) return 11;
        FiClos iStored = (FiClos)call(iStore, (FiWord)cCounter, (FiWord)iWrite);
        if (!iStored || call(iStored, 750) != 750 || call(cCounter, 0) != 750)
                return 12;
        FiClos stored[4] = { cCounter, iWrite, cReadOther, iWriteOther };
        fiStoForceGC();
        if (call(cStored, 700) != 700 || call(stored[0], 0) != 700 ||
            call(stored[1], 800) != 800 || call(cCounter, 0) != 800)
                return 9;
        FiClos nestedRead = NULL, nestedWrite = NULL, nestedInnerRead = NULL, nestedInnerWrite = NULL;
        ((void (*)(FiEnv, FiWord, FiClos *, FiClos *, FiClos *, FiClos *))COMPILED_MAKE_NESTED->prog->fun)
                (COMPILED_MAKE_NESTED->env, 700, &nestedRead, &nestedWrite,
                 &nestedInnerRead, &nestedInnerWrite);
        FiClos nestedIRead = fintBridgeMakeClosureInEnv((char *)"outerRead", nestedRead->env);
        FiClos nestedIWrite = fintBridgeMakeClosureInEnv((char *)"outerWrite", nestedRead->env);
        FiClos nestedIInnerRead = fintBridgeMakeClosureInEnv((char *)"innerRead", nestedRead->env);
        FiClos nestedIInnerWrite = fintBridgeMakeClosureInEnv((char *)"innerWrite", nestedRead->env);
        if (!nestedIRead || !nestedIWrite || call(nestedIRead, 0) != 700 ||
            !nestedIInnerRead || !nestedIInnerWrite || call(nestedIInnerRead, 0) != 700 ||
            call(nestedIInnerWrite, 900) != 900 || call(nestedInnerRead, 0) != 900 ||
            call(nestedIWrite, 800) != 800 || call(nestedRead, 0) != 800 ||
            call(nestedInnerRead, 0) != 900)
                return 7;
        if (call(stored[2], 0) != 600 || call(stored[3], 1000) != 1000)
                return 8;
        std::printf("shared-cell=pass\nmultiple-slots=pass\nescaping-levels=pass\nclosure-storage=pass\nvalue=1000\n");
        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return 0;
}
