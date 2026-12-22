/*****************************************************************************
 *
 * docformat.h: Presentation of compiler-selected documentary meanings.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Presentation consumes compiler-selected meanings and available destinations.
#ifndef ALDOR_DOCFORMAT_H
#define ALDOR_DOCFORMAT_H
#include "docview.h"

namespace aldor::documentation {
enum class Format { Markdown, Latex };
// LaTeX accepts #anchor destinations in an explicitly shared publication;
// Markdown can also address actual available output files.
struct Destination {
        std::string uri;
};
// Return false when documentation is unavailable. Never resolve a name here.
using TargetLookup = bool (*)(Syme, Format, Destination &, void *context);
using TargetNotice = void (*)(Syme, const std::vector<Syme> &owners, Format,
                              const std::string &anchor, FileName output,
                              void *context);
void docRender(const Document &, FILE *markdown, FileName markdownName,
               FILE *latex, FileName latexName, TargetLookup = nullptr,
               void *context = nullptr, TargetNotice = nullptr);
}
#endif
