/*****************************************************************************
 *
 * of_peepnew.h: B41.4 — New Peephole Optimizer. Compiler-private, opt-in
 * replacement.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.4 — New Peephole Optimizer. Compiler-private, opt-in replacement.
#ifndef ALDOR_OF_PEEPNEW_H
#define ALDOR_OF_PEEPNEW_H
#include "foamscalarsem.h"
#include <array>
#include <cstddef>
enum class PeepNewFamily {
        Logical,
        Integer,
        Floating,
        Conversion,
        Control,
        Structure,
        Count
};
struct PeepNewStats {
        std::size_t visited = 0, rewritten = 0, maxRootRewrites = 0,
                    totalQueries = 0, totalCachePeak = 0;
        std::array<std::size_t, unsigned(PeepNewFamily::Count)> families{};
};
Foam peepNewUnit(Foam, bool, aldor::scalar::Target = {},
                 PeepNewStats * = nullptr);
Foam peepNewProg(Foam, bool, aldor::scalar::Target = {},
                 PeepNewStats * = nullptr, Foam formats = nullptr);
#endif
