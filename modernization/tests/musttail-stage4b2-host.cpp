#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <string>

extern "C" int INIT_NAME(void);
extern "C" FiClos COMPILED_MODULE_INIT;
extern "C" FiClos COMPILED_A_REF;
extern "C" FiClos COMPILED_ORDINARY;
extern String compRootDir;

int main(int argc, char **argv)
{
        if (argc != 2 && argc != 3) return 64;
        FiWord rounds = argc == 3 ? (FiWord)std::strtoul(argv[2], NULL, 10) : 2000000;
        osInit();
        compRootDir = osGetEnv("ALDORROOT");
        compInit();
        std::string root = compRootDir;
        arAddLibraryFile(strCopy((root + "/lib/libaxllib.al").c_str()));
        arAddLibraryFile(strCopy((root + "/lib/libaldor.al").c_str()));

        fintBridgePrepare();
        fintFile(FileName::parse(argv[1]));
        FiClos interpreted = fintBridgeMakeClosure((char *)"interpretedB");
        if (!interpreted || interpreted->prog->fun || !interpreted->prog->fcall)
                return 2;
        fintBridgeSetActive(1);
        if (INIT_NAME() != 0) return 3;
        ((void (*)(FiEnv))COMPILED_MODULE_INIT->prog->fun)(COMPILED_MODULE_INIT->env);
        if (!COMPILED_A_REF || !COMPILED_A_REF->prog->fcall ||
            !COMPILED_ORDINARY || !COMPILED_ORDINARY->prog->fcall)
                return 4;

        using Uniform = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);
        Uniform compiledA = (Uniform)COMPILED_A_REF->prog->fcall;
        Uniform ordinary = (Uniform)COMPILED_ORDINARY->prog->fcall;
        FiFluidStack fluidBaseline = fiGlobalFluidStack;
        FiStateChain exceptionBaseline = fiGlobStates;
        void *contextBaseline = fiThreadState.interpreterContext;
        fiDeclareNewState(hostState);
        if (fiSaveState(hostState)) {
                fiRestoreState(hostState);
                return 5;
        }
        FiWord direct = compiledA(COMPILED_A_REF->env, (FiWord)interpreted,
                                  rounds, 0);
        FiWord nested = ordinary(COMPILED_ORDINARY->env, (FiWord)interpreted,
                                 10, 0);
        fiRestoreState(hostState);
        if (fiGlobalFluidStack != fluidBaseline || fiGlobStates != exceptionBaseline ||
            fiThreadState.interpreterContext != contextBaseline) {
                std::fprintf(stderr, "mixed transfer failed to restore dynamic/interpreter state\n");
                return 6;
        }
        std::printf("alternating=%lu\nordinary=%lu\n", direct, nested);
        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return direct == 42 && nested == 43 ? 0 : 1;
}
