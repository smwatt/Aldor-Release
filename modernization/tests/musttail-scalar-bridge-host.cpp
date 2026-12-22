#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include <cstdio>
#include <string>

extern "C" int SCALAR_MODULE_INIT(void);
extern "C" FiClos SCALAR_MODULE;
extern "C" FiClos SCALAR_APPLY;
extern "C" FiClos SCALAR_IDENTITY;
extern "C" FiClos SCALAR_APPLY_D;
extern "C" FiClos SCALAR_IDENTITY_D;
extern String compRootDir;

int main(int argc, char **argv)
{
        if (argc != 2) return 64;
        osInit();
        compRootDir = osGetEnv("ALDORROOT");
        compInit();
        std::string root = compRootDir;
        arAddLibraryFile(strCopy((root + "/lib/libaxllib.al").c_str()));
        arAddLibraryFile(strCopy((root + "/lib/libaldor.al").c_str()));

        fintBridgePrepare();
        fintFile(FileName::parse(argv[1]));
        FiClos interpretedIdentity = fintBridgeMakeClosure((char *)"interpIdentity");
        FiClos interpretedApply = fintBridgeMakeClosure((char *)"interpApply");
        FiClos interpretedIdentityD = fintBridgeMakeClosure((char *)"interpIdentityD");
        FiClos interpretedApplyD = fintBridgeMakeClosure((char *)"interpApplyD");
        if (!interpretedIdentity || !interpretedApply ||
            !interpretedIdentityD || !interpretedApplyD ||
            interpretedIdentity->prog->fun || !interpretedIdentity->prog->fcall ||
            interpretedApply->prog->fun || !interpretedApply->prog->fcall ||
            interpretedIdentityD->prog->fun || !interpretedIdentityD->prog->fcall ||
            interpretedApplyD->prog->fun || !interpretedApplyD->prog->fcall)
                return 2;

        fintBridgeSetActive(1);
        if (SCALAR_MODULE_INIT() != 0) return 3;
        ((void (*)(FiEnv))SCALAR_MODULE->prog->fun)(SCALAR_MODULE->env);
        if (!SCALAR_APPLY || !SCALAR_APPLY->prog->fcall ||
            !SCALAR_IDENTITY || !SCALAR_IDENTITY->prog->fcall ||
            !SCALAR_APPLY_D || !SCALAR_APPLY_D->prog->fcall ||
            !SCALAR_IDENTITY_D || !SCALAR_IDENTITY_D->prog->fcall)
                return 4;

        using Entry = FiGenericEntry;
        Entry compiledApply = (Entry)SCALAR_APPLY->prog->fcall;
        Entry compiledApplyD = (Entry)SCALAR_APPLY_D->prog->fcall;
        Entry interpretedApplyEntry = (Entry)interpretedApply->prog->fcall;
        Entry interpretedApplyEntryD = (Entry)interpretedApplyD->prog->fcall;
        constexpr FiWord sfSamples[] = {
                UINT64_C(0x80000000), UINT64_C(0x7f800000),
                UINT64_C(0x00000001), UINT64_C(0x007fffff),
                UINT64_C(0x7fc12345)
        };
        constexpr FiWord dfSamples[] = {
                UINT64_C(0x8000000000000000), UINT64_C(0x7ff0000000000000),
                UINT64_C(0x0000000000000001), UINT64_C(0x000fffffffffffff),
                UINT64_C(0x7ff8123456789abc)
        };
        for (FiWord sample : sfSamples) {
                FiWord cToI = compiledApply(SCALAR_APPLY->env,
                                            (FiWord)interpretedIdentity,
                                            sample, 0);
                FiWord iToC = interpretedApplyEntry(interpretedApply->env,
                                                    (FiWord)SCALAR_IDENTITY,
                                                    sample, 0);
                if (cToI != sample || iToC != sample) return 5;
        }
        for (FiWord sample : dfSamples) {
                FiWord cToI = compiledApplyD(SCALAR_APPLY_D->env,
                                             (FiWord)interpretedIdentityD,
                                             sample, 0);
                FiWord iToC = interpretedApplyEntryD(interpretedApplyD->env,
                                                     (FiWord)SCALAR_IDENTITY_D,
                                                     sample, 0);
                if (cToI != sample || iToC != sample) return 6;
        }
        std::printf("SFlo edge-patterns-preserved=%lu\nDFlo edge-patterns-preserved=%lu\n",
                    (FiWord)(sizeof(sfSamples) / sizeof(sfSamples[0])),
                    (FiWord)(sizeof(dfSamples) / sizeof(dfSamples[0])));

        fintBridgeSetActive(0);
        fintFini();
        compFini();
        return 0;
}
