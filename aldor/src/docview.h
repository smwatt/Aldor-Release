/*****************************************************************************
 *
 * docview.h: Semantic documentary occurrences for AS and AO recovery.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Semantic documentary occurrences shared by AS/AO recovery and presentation.
#ifndef ALDOR_DOCVIEW_H
#define ALDOR_DOCVIEW_H
#include "axlobs.h"
#include <memory>
#include <string>
#include <string_view>
#include <vector>

namespace aldor::documentation {
// Compiler-selected exporter qualification; no lookup or spelling matching.
bool   docExporterOwners(Syme, std::vector<Syme> &);
size_t docCodeEnd(std::string_view, size_t);
size_t docReferenceEnd(std::string_view, size_t);
size_t docMathEnd(std::string_view, size_t);
struct SemanticSpan {
        size_t begin, end;
        Syme   meaning;
        bool   declaration = false;
};
struct Reference {
        size_t begin, end;
        bool   explicitReference;
        AbSyn syntax; // Ordinary inferred syntax with its selected compiler Symes.
        Syme        meaning = nullptr;
        std::string failure, diagnosticText;
};
enum class DeclarationKind { Value, Category, Domain };
struct Entry {
        DeclarationKind kind = DeclarationKind::Value;
        AbSyn           site = nullptr;
        Syme            meaning = nullptr;
        Stab            scope = nullptr;
        std::unique_ptr<abLogic, decltype(&ablogFree)> conditions{nullptr,
                                                                  ablogFree};
        std::string               signature, body, condition, base;
        bool                      isDefault = false;
        std::vector<Entry>        members;
        std::vector<Reference>    references;
        std::vector<Doc::Part>    parts;
        std::vector<SemanticSpan> signatureReferences, conditionReferences,
                baseReferences;
        // A four-plus block introduces a run of siblings. Like the file preamble
        // it has text and resolved references, but no declaration or export.
        bool
        isSection() const
        {
                return !meaning && signature.empty();
        }
};
// Source occurrences retain spelling, attachment and order; all semantic
// identities remain the compiler's Symes, serialized in its normal tables.
struct Document {
        List<void *> roots =
                nullptr; // Managed handles in otherwise untraced STL storage.
        std::string        name, identity;
        Entry              file;
        std::vector<Entry> entries;
};
}
#endif
