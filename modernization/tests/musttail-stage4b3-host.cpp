#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <string>

extern "C" int INIT_NAME(void);
extern "C" FiClos COMPILED_MODULE_INIT;
extern "C" FiClos COMPILED_APPLY;
extern "C" FiClos COMPILED_RETURN;
extern "C" FiClos COMPILED_FORWARD;
extern "C" FiClos COMPILED_CHAIN_A;
extern "C" FiClos COMPILED_CHAIN_C;
extern "C" FiClos COMPILED_STEP;
extern "C" FiClos COMPILED_INC;
extern String compRootDir;

using Uniform = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);

static FiWord
call(FiClos closure, FiWord a0 = 0, FiWord a1 = 0, FiWord a2 = 0)
{
        if (!closure || !closure->prog || !closure->prog->fcall) {
                std::fprintf(stderr, "closure has no uniform generic entry\n");
                std::abort();
        }
        return ((Uniform)closure->prog->fcall)(closure->env, a0, a1, a2);
}

int main(int argc, char **argv)
{
        FiWord transfers = argc == 2 ? std::strtoul(argv[1], NULL, 10) : 2000000;
        osInit();
        compRootDir = osGetEnv("ALDORROOT");
        compInit();
        std::string root = compRootDir;
        arAddLibraryFile(strCopy((root + "/lib/libaxllib.al").c_str()));
        arAddLibraryFile(strCopy((root + "/lib/libaldor.al").c_str()));

        fintBridgePrepare();
        fintFile(FileName::parse("interpreted.ao"));
        FiClos iInc = fintBridgeMakeClosure((char *)"interpretedInc");
        FiClos iApply = fintBridgeMakeClosure((char *)"interpretedApply");
        FiClos iReturn = fintBridgeMakeClosure((char *)"interpretedReturn");
        FiClos iForward = fintBridgeMakeClosure((char *)"interpretedForward1");
        FiClos iChainB = fintBridgeMakeClosure((char *)"interpretedChainB");
        FiClos iStep = fintBridgeMakeClosure((char *)"interpretedStep");
        if (!iInc || !iApply || !iReturn || !iForward || !iChainB || !iStep)
                return 2;

        fintBridgeSetActive(1);
        if (INIT_NAME() != 0) return 3;
        ((void (*)(FiEnv))COMPILED_MODULE_INIT->prog->fun)(COMPILED_MODULE_INIT->env);
        FiClos cApply = COMPILED_APPLY;
        FiClos cReturn = COMPILED_RETURN;
        FiClos cForward = COMPILED_FORWARD;
        FiClos cChainA = COMPILED_CHAIN_A;
        FiClos cChainC = COMPILED_CHAIN_C;
        FiClos cStep = COMPILED_STEP;
        FiClos cInc = COMPILED_INC;

        if (call(cApply, (FiWord)iInc, 9) != 10 ||
            call(cApply, (FiWord)cInc, 9) != 11 ||
            call(iApply, (FiWord)cInc, 9) != 11 ||
            call(iApply, (FiWord)iInc, 9) != 10)
                return 4;

        FiClos returnedFromC = (FiClos)call(cReturn, (FiWord)iInc);
        FiClos returnedFromI = (FiClos)call(iReturn, (FiWord)cInc);
        FiClos forwardedFromC = (FiClos)call(cForward, (FiWord)iInc);
        FiClos forwardedFromI = (FiClos)call(iForward, (FiWord)cInc);
        if (call(returnedFromC, 10) != 11 || call(returnedFromI, 10) != 12 ||
            call(forwardedFromC, 10) != 11 || call(forwardedFromI, 10) != 12)
                return 5;

        FiWord nested = call(cChainA, (FiWord)iChainB,
                            (FiWord)cChainC, (FiWord)iInc);
        if (nested != 44) return 6;

        FiFluidStack fluidBaseline = fiGlobalFluidStack;
        FiStateChain exceptionBaseline = fiGlobStates;
        void *contextBaseline = fiThreadState.interpreterContext;
        FiWord loop = call(cStep, (FiWord)iStep, (FiWord)cStep, transfers);
        if (loop != 42 || fiGlobalFluidStack != fluidBaseline ||
            fiGlobStates != exceptionBaseline ||
            fiThreadState.interpreterContext != contextBaseline) {
                std::fprintf(stderr, "mixed closure loop failed state restoration\n");
                return 7;
        }

        std::printf("callbacks=pass\nreturns=pass\nforwarding=pass\nnested=%lu\ntail=%lu\n",
                    nested, loop);
        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return 0;
}
