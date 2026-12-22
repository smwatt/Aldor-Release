/*****************************************************************************
 *
 * of_cfoldnew.h: B41.2 — New Constant Folder. The historical folder remains
 * the default.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.2 — New Constant Folder. The historical folder remains the default.
#ifndef ALDOR_OF_CFOLDNEW_H
#define ALDOR_OF_CFOLDNEW_H
#include "foamscalarsem.h"
#include <cstddef>
#include <array>
struct CfoldNewStats {
        std::size_t visited = 0, attempted = 0, folded = 0, castsRemoved = 0,
                    promoted = 0;
        std::array<std::size_t,
                   unsigned(aldor::scalar::Refusal::ResultEncoding) + 1>
                refused{};
};
// The return value means newly promoted constant exports, not any expression change.
// Missing target facts stay unknown. Stats are optional and compiler-local.
bool cfoldNewUnit(Foam, bool foldAll, bool foldFloat,
                  aldor::scalar::Target = {}, CfoldNewStats * = nullptr);
#endif
