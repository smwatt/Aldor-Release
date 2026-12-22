// Full AO type decoding, independently of the source/client lazy-import path.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axltop.h"
#include "archive.h"
#include "lib.h"
#include "syme.h"
#include "tform.h"
#include <cstdio>

extern String compRootDir; // Existing compiler driver state, axlcomp.cpp.

int main(int argc, char **argv)
{
        if (argc != 2) return 2;
        osInit();
        compRootDir = strCopyIf(osGetEnv("ALDORROOT"));
        compInit();
        arAddLibraryFile(strConcat(compRootDir, "/lib/libaxllib.al"));
        arAddLibraryFile(strConcat(compRootDir, "/lib/libfoam.al"));
        Lib lib = libRead(FileName::parse(argv[1]));
        libGetAllSymes(lib);
        unsigned carriers = 0;
        for (unsigned i = 0; i < lib->symec; ++i) {
                symeType(lib->symev[i]);
                FoamTag tag = symeDataCarrier(lib->symev[i]);
                if (tag != FOAM_LIMIT) {
                        if (!tfDataCarrierSupported(tag)) return 1;
                        ++carriers;
                }
        }
        std::printf("types=%lu carriers=%u\n", (unsigned long)lib->typec, carriers);
        libClose(lib); compFini();
        return 0;
}
