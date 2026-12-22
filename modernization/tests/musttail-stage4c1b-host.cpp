#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <sys/resource.h>

extern "C" int INIT_NAME(void);
extern "C" FiClos COMPILED_MODULE_INIT;
extern "C" FiClos COMPILED_MAKE_STEPS;
extern String compRootDir;

using Uniform = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);
using Step = FiWord (*)(FiEnv, FiWord, FiWord, FiWord);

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
        fintBridgeSetActive(1);
        if (INIT_NAME() != 0) return 2;
        ((void (*)(FiEnv))COMPILED_MODULE_INIT->prog->fun)(COMPILED_MODULE_INIT->env);

        FiClos maker = COMPILED_MAKE_STEPS;
        FiClos compiledStep = NULL, readOuter = NULL, readInner = NULL;
        ((void (*)(FiEnv, FiWord, FiClos *, FiClos *, FiClos *))maker->prog->fun)
                (maker->env, 10, &compiledStep, &readOuter, &readInner);
        FiClos interpretedMaker = fintBridgeMakeClosure((char *)"makeInterpretedSteps");
        if (!interpretedMaker) return 3;
        FiClos interpretedTemplate = (FiClos)((Uniform)interpretedMaker->prog->fcall)
                (interpretedMaker->env, 10, 0, 0);
        if (!interpretedTemplate || !interpretedTemplate->env ||
            !interpretedTemplate->env->next || !interpretedTemplate->env->next->next ||
            !compiledStep->env || !compiledStep->env->next) {
                std::fprintf(stderr, "missing captured levels for shared mixed tail closure\n");
                return 3;
        }
        /* Preserve the interpreter-created lexical tail (including its own
         * operator/global environment) while pointing its two user levels
         * at the compiled closure's canonical typed storage. */
        FiEnv interpInner = interpretedTemplate->env;
        FiEnv interpOuter = interpInner->next;
        interpInner->level = compiledStep->env->level;
        interpOuter->level = compiledStep->env->next->level;
        FiClos interpretedStep = fintBridgeMakeClosureInEnv(
                (char *)"interpretedCapturedStep", interpInner);
        if (!compiledStep || !readOuter || !readInner || !interpretedStep) {
                std::fprintf(stderr, "could not bind mixed tail closures to shared captured levels\n");
                return 3;
        }

        /* Each implementation mutates both shared cells before transferring
         * through the closure-valued next argument.  The captured environment
         * escaped maker's native activation before the loop begins. */
        FiWord value = ((Uniform)compiledStep->prog->fcall)(
                compiledStep->env, (FiWord)interpretedStep,
                (FiWord)compiledStep, transfers);
        FiWord outer = ((Uniform)readOuter->prog->fcall)(readOuter->env, 0, 0, 0);
        FiWord inner = ((Uniform)readInner->prog->fcall)(readInner->env, 0, 0, 0);
        FiWord expected = transfers ? 1 : 10;
        if (value != expected || outer != expected || inner != expected) {
                std::fprintf(stderr, "captured tail mismatch: result=%lu outer=%lu inner=%lu expected=%lu\n",
                             value, outer, inner, expected);
                return 4;
        }
        struct rusage usage;
        getrusage(RUSAGE_SELF, &usage);
        std::printf("captured-tail=%lu outer=%lu inner=%lu maxrss=%ld\n",
                    value, outer, inner, usage.ru_maxrss);
        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return 0;
}
