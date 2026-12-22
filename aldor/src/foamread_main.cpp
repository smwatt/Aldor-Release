/*****************************************************************************
 *
 * foamread_main.cpp: Standalone textual FOAM reader driver.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/*
 * Standalone FOAM text reader.  Temporary thin driver against libascomp.a;
 * it intentionally uses the existing compiler initialization for now.
 */
#include "axltop.h"
#include "foam_read.h"
#include <cstdio>

int
main(int argc, MutString *argv)
{
        osFixCmdLine(&argc, &argv);
        if (argc != 2) {
                std::fprintf(stderr, "usage: foamread input.fm\n");
                return 2;
        }
        osInit();
        compInit();
        FileName fn = FileName::parse(argv[1]);
        FILE    *input = std::fopen(argv[1], "rb");
        if (!input) {
                std::perror(argv[1]);
                compFini();
                return 2;
        }
        Foam foam = foamRdText(input, &fn, NULL);
        std::fclose(input);
        if (!foam) {
                compFini();
                return 1;
        }
        foamWrSExpr(stdout, foam, SXRW_NoSrcPos);
        std::fputc('\n', stdout);
        foamFree(foam);
        compFini();
        return 0;
}
