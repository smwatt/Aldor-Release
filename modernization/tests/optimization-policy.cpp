// Exercise the production option parser, including repeated embedded sessions.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#include "axltop.h"
#include "optfoam.h"
#include <cstring>

extern void optPrintOpts(void);

int main(int argc, char **argv)
{
        optSetInit();
        for (int i = 1; i < argc; ++i) {
                if (!std::strcmp(argv[i], "reset")) optSetInit();
                else if (!std::strcmp(argv[i], "O")) optSetStdOptimization();
                else if (optSetOptimization(argv[i])) return 2;
        }
        optPrintOpts();
        return 0;
}
