#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include "store.h"
#include <chrono>
#include <cstdio>
#include <string>

extern "C" int INIT_NAME(void);
extern "C" FiClos APPLY_MODULE_INIT;
extern "C" FiClos APPLY_INTERPRETED;
extern "C" FiClos APPLY_TWICE;
extern "C" FiClos COMPILED_CLEANUP;
extern String compRootDir;

static FiWord
noopCleanup(FiEnv, FiWord, FiWord, FiWord)
{
        return 0;
}

int main(int argc, char **argv)
{
        if (argc != 2) return 64;
        osInit();
        compRootDir = osGetEnv("ALDORROOT");
        compInit();
        std::string root = compRootDir;
        arAddLibraryFile(strCopy((root + "/lib/libaxllib.al").c_str()));
        arAddLibraryFile(strCopy((root + "/lib/libaldor.al").c_str()));

        /* Retain the loaded FOAM unit before fintFile's normal finalization. */
        fintBridgePrepare();
        fintFile(FileName::parse(argv[1]));
        FiClos interpreted = fintBridgeMakeClosure((char *)"interpEcho");
        FiClos interpretedCleanup = fintBridgeMakeClosure((char *)"interpCleanup");
        FiClos interpretedCleanupThrow = fintBridgeMakeClosure((char *)"interpCleanupThrow");
        if (!interpreted || !interpretedCleanup || !interpretedCleanupThrow) {
                std::fprintf(stderr, "could not materialize interpreted test closures from FOAM\n");
                return 2;
        }
        /* A genuine interpreter FiProg has no legacy typed entry. */
        if (interpreted->prog->fun || !interpreted->prog->fcall) return 3;

        fintBridgeSetActive(1);
        if (INIT_NAME() != 0) return 4;
        ((void (*)(FiEnv))APPLY_MODULE_INIT->prog->fun)(APPLY_MODULE_INIT->env);

        FiFluidStack fluidBaseline = fiGlobalFluidStack;
        FiDynamicScope dynamicScopeBaseline = fiThreadState.dynamicScopes;
        void *contextBaseline = fiThreadState.interpreterContext;
        FiStateChain exceptionBaseline = fiGlobStates;
        FiDynamicScope cleanupFluidScope = fiDynamicScopeEnter(FI_DYN_FLUID);
        FiFluid cleanupCell = fiAddFluid((char *)"cleanupLevel");
        fiSetFluid(cleanupCell, 73);
        using Uniform = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);
        Uniform apply = (Uniform)APPLY_INTERPRETED->prog->fcall;
        Uniform twice = (Uniform)APPLY_TWICE->prog->fcall;
        fiDeclareNewState(hostState);
        if (fiSaveState(hostState)) {
                fiRestoreState(hostState);
                std::fprintf(stderr, "unexpected exception during mixed call\n");
                return 6;
        }
        FiWord first = apply(APPLY_INTERPRETED->env, (FiWord)interpreted, 41, 0);
        FiWord nested = twice(APPLY_TWICE->env, (FiWord)interpreted, 42, 0);

        /* Cleanup closures use the same uniform entry from either execution
         * engine. Unwinding runs them in LIFO order while their dynamic scope
         * is still active, then a second unwind proves exactly-once removal. */
        FiDynamicScope actionBase = fiThreadState.dynamicScopes;
        FiDynamicScope actionOuter = fiDynamicScopeEnter(FI_DYN_ACTION);
        fiDynamicScopeRegisterAction(actionOuter, interpretedCleanup);
        FiDynamicScope actionInner = fiDynamicScopeEnter(FI_DYN_ACTION);
        fiDynamicScopeRegisterAction(actionInner, COMPILED_CLEANUP);
        interpretedCleanup = NULL;
        stoGc();
        fiDynamicScopeUnwindTo(actionBase);
        fiDynamicScopeUnwindTo(actionBase);

        /* If an action raises while an enclosing scope is being unwound, the
         * running action is skipped on reentry, while still-pending enclosing
         * actions run once before the exception reaches this handler. */
        int cleanupExceptionCaught = 0;
        {
                fiDeclareNewState(actionExceptionState);
                if (fiSaveState(actionExceptionState)) {
                        fiRestoreState(actionExceptionState);
                        cleanupExceptionCaught = 1;
                }
                else {
                        FiDynamicScope exceptionActionBase = fiThreadState.dynamicScopes;
                        FiDynamicScope exceptionOuter = fiDynamicScopeEnter(FI_DYN_ACTION);
                        fiDynamicScopeRegisterAction(exceptionOuter, COMPILED_CLEANUP);
                        FiDynamicScope exceptionInner = fiDynamicScopeEnter(FI_DYN_ACTION);
                        fiDynamicScopeRegisterAction(exceptionInner, interpretedCleanupThrow);
                        fiDynamicScopeUnwindTo(exceptionActionBase);
                        fiRestoreState(actionExceptionState);
                }
        }
        fiRestoreState(hostState);
        fiDynamicScopeLeave(cleanupFluidScope);
        if (fiGlobalFluidStack != fluidBaseline ||
            fiThreadState.dynamicScopes != dynamicScopeBaseline ||
            fiThreadState.interpreterContext != contextBaseline ||
            fiGlobStates != exceptionBaseline) {
                std::fprintf(stderr, "interpreter context or fluid baseline was not restored\n");
                return 5;
        }
        std::printf("first=%lu\nnested=%lu\n", first, nested);
        struct _FiProg noopProg = {};
        struct _FiClos noopClosure = {};
        noopProg.fcall = (FiFun)noopCleanup;
        noopClosure.prog = &noopProg;
        const unsigned iterations = 100000;
        auto started = std::chrono::steady_clock::now();
        for (unsigned i = 0; i < iterations; ++i) {
                FiDynamicScope scope = fiDynamicScopeEnter(FI_DYN_ACTION);
                fiDynamicScopeLeave(scope);
        }
        auto noActionDone = std::chrono::steady_clock::now();
        for (unsigned i = 0; i < iterations; ++i) {
                FiDynamicScope scope = fiDynamicScopeEnter(FI_DYN_ACTION);
                fiDynamicScopeRegisterAction(scope, &noopClosure);
                fiDynamicScopeLeave(scope);
        }
        auto actionDone = std::chrono::steady_clock::now();
        double recordSeconds = std::chrono::duration<double>(noActionDone - started).count();
        double actionSeconds = std::chrono::duration<double>(actionDone - noActionDone).count();
        std::fprintf(stderr, "cleanup benchmark: %u scope entries/exits %.6fs; "
                             "with uniform action %.6fs\n",
                     iterations, recordSeconds, actionSeconds);
        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return first == 41 && nested == 42 && cleanupExceptionCaught ? 0 : 1;
}
