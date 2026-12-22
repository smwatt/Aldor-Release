/*****************************************************************************
 *
 * docgen.h: Semantic source-documentation extraction and AO retention.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Semantic documentary extraction and AO occurrence retention, independent of
// presentation. The normal library tables own all serialized meanings/types.
#ifndef ALDOR_DOCGEN_H
#define ALDOR_DOCGEN_H
#include "axlobs.h"

inline constexpr char docMarkdownHeader[] =
        "<!-- Generated Aldor documentation. -->\n";
inline constexpr char docLatexHeader[] =
        "% Generated Aldor documentation; include in a LaTeX document.\n";

struct DocSourceAttachments;
namespace aldor::documentation {
class TargetCatalog;
struct Document;
}
extern DocSourceAttachments *docCollectSections(List<Token>, FileName);
extern void docLimitSections(DocSourceAttachments *, List<Token>);
extern void docPreserveAttachments(DocSourceAttachments *, AbSyn);
extern void docFreeAttachments(DocSourceAttachments *);

namespace aldor::documentation {
Document *docExtract(AbSyn, FileName, String unitId,
                     const DocSourceAttachments *);
void      docResolve(Document &);
void      docDiagnostics(const Document &);
void      docFree(Document *);
SymeList  docMeanings(const Document &);
void      docToBuffer(Lib, Buffer, const Document &);
Document *docFromBuffer(Lib, Buffer);
Document *docFromLibrary(Lib);
}
#endif
