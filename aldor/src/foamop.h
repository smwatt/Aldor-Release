/*****************************************************************************
 *
 * foamop.h: FOAM operation selectors. Node tags and operation selectors are
 * separate.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* FOAM operation selectors. Node tags and operation selectors are separate
 * namespaces. Scalar entries describe signatures, never executable support.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#ifndef _FOAMOP_H_
#define _FOAMOP_H_
#include "foam.h"
#include "foamscalar.h"
#include "foamc_chain.h"
#include <cstdint>

using FoamOp = std::uint16_t;
constexpr unsigned FOAM_OP_FAMILY_SHIFT = 11, FOAM_OP_WIDTH_SHIFT = 8;
constexpr unsigned FOAM_OP_MODE_SHIFT = 6, FOAM_OP_OPERATION_SHIFT = 0;
constexpr unsigned FOAM_OP_FAMILY_MASK = 31, FOAM_OP_WIDTH_MASK = 7;
constexpr unsigned FOAM_OP_MODE_MASK = 3, FOAM_OP_OPERATION_MASK = 63;
constexpr unsigned FOAM_OP_LEGACY_MASK = 2047;
constexpr unsigned FOAM_OP_SCALAR_FIRST = 1, FOAM_OP_SCALAR_LAST = 8;
constexpr unsigned FOAM_OP_REFERENCE_FIRST = 16, FOAM_OP_FAMILY_LAST = 31;
enum class FoamOpFamily : unsigned {
        Legacy,
        Bits,
        Int,
        Nat,
        Flo,
        Char,
        Modular,
        Multiword,
        Conversions
};
enum class FoamOpMode : unsigned { Ordinary, Sat, Chk, Rnd };
constexpr unsigned
foamOpFamily(FoamOp op)
{
        return op >> FOAM_OP_FAMILY_SHIFT;
}
constexpr unsigned
foamOpWidth(FoamOp op)
{
        return (op >> FOAM_OP_WIDTH_SHIFT) & FOAM_OP_WIDTH_MASK;
}
constexpr unsigned
foamOpMode(FoamOp op)
{
        return (op >> FOAM_OP_MODE_SHIFT) & FOAM_OP_MODE_MASK;
}
constexpr unsigned
foamOpOperation(FoamOp op)
{
        return op & FOAM_OP_OPERATION_MASK;
}
constexpr bool
foamOpLegacy(unsigned op)
{
        return op < unsigned(FOAM_BVAL_LIMIT);
}
/* The orthogonal encoder deliberately excludes family zero. Its low 11 bits
 * are an ordinal, not three independent fields. Failure leaves out unchanged. */
constexpr bool
foamOpEncode(unsigned family, unsigned width, unsigned mode, unsigned operation,
             FoamOp &out)
{
        if (!family || family > FOAM_OP_FAMILY_MASK ||
            width > FOAM_OP_WIDTH_MASK || mode > FOAM_OP_MODE_MASK ||
            operation > FOAM_OP_OPERATION_MASK)
                return false;
        out = FoamOp((family << FOAM_OP_FAMILY_SHIFT) |
                     (width << FOAM_OP_WIDTH_SHIFT) |
                     (mode << FOAM_OP_MODE_SHIFT) | operation);
        return true;
}
constexpr bool
foamOpEncodeLegacy(unsigned ordinal, FoamOp &out)
{
        if (!foamOpLegacy(ordinal))
                return false;
        out = FoamOp(ordinal);
        return true;
}
static_assert(sizeof(FoamOp) == 2 && FOAM_BVAL_LIMIT <= 2048);
static_assert((31u << 11 | 7u << 8 | 3u << 6 | 63u) == 65535);

/* Signatures are resolved per selector. Each argument/result has an independent
 * type, optional aggregate format and value/immediate role; conversions need
 * not share the selector's width. No scalar-return or fixed arity assumption. */
struct FoamOpSlot {
        FoamTag        type;
        int            format;
        bool           immediate;
        FoamScalarType scalar{};
        bool           selectorWidth = false;
        int            widthDelta = 0;
};
inline FoamOpSlot
foamOpResolveSlot(FoamOp op, FoamOpSlot slot)
{
        if (!slot.scalar.code)
                return slot;
        if (slot.selectorWidth)
                slot.scalar.code =
                        std::uint16_t((slot.scalar.code & ~7u) |
                                      (foamOpWidth(op) + slot.widthDelta));
        FoamScalarInfo info;
        if (foamScalarInfo(slot.scalar, info))
                slot.type = info.carrier;
        return slot;
}
enum class FoamOpSupport { Unknown, Unsupported, Implemented, Approximate };
inline bool
foamOpExecutable(FoamOpSupport s)
{
        return s == FoamOpSupport::Implemented ||
               s == FoamOpSupport::Approximate;
}
enum class FoamOpBackend { Interpreter, C99, CommonLisp, Scheme };
enum class FoamOpException { Unspecified, CannotRaise, MayRaise };
// Indices describe mathematical value flow, independently of native flags.
// In particular a word-threaded operation may produce 2 or a full product high
// word; its state must never be narrowed to Bits1 by chain recognition.
enum class FoamChainState { None, Bit, Word };
enum class FoamChainNative { None, Add, Sub, MulAdd, Divide };
struct FoamChainMetadata {
        int      input = -1, output = -1;
        unsigned hintedOperation =
                64; // Outside the authoritative six-bit registry.
        FoamChainState  state = FoamChainState::None;
        bool            hinted = false;
        FoamChainNative native = FoamChainNative::None;
        // A candidate invariant operand, independently proved before reuse.
        // This describes mathematical arguments, never native state contents.
        int      invariant = -1;
        unsigned identifiedOperation = 64;
        bool     identified =
                false; // Literal Bits32 ChainId followed by Bits2 position.
};
struct FoamOpDescriptor {
        const char       *name;
        unsigned          argumentCount, resultCount;
        const FoamOpSlot *arguments, *results;
        bool              hasSideEffects;
        FoamOpException   exceptions;
        FoamOpSupport     backends[4];
        bool              scalarTemplate = false;
        FoamChainMetadata chain{};
};
/* One resolver per family, not per expanded opcode. The resolver rejects
 * unassigned operations and checks operation-specific width/mode applicability.
 * Family 16+ may interpret the low fields differently; masks are raw fields. */
/* Explicit compile-time parameters, in the operation's declared immediate
 * order. Resolvers may use them to select conversion destination signatures. */
struct FoamOpParameters {
        const AInt *values = nullptr;
        unsigned    count = 0;
};
using FoamOpResolver = const FoamOpDescriptor *(*)(FoamOp, FoamOpParameters);
struct FoamOpFamilyInfo {
        unsigned       family, widths, modes;
        FoamOpResolver resolve;
};
const FoamOpDescriptor *foamScalarOpDescriptor(FoamOp);

FoamOpSupport foamScalarSupport(FoamOp, FoamOpBackend);
// Source generation and final bounded lowering share one traversal. B41.6
// keeps the canonical hash intrinsic intact while source optimization runs.
// Existing explicit-target callers request final lowering by default; the
// selected-target entry is used for initial source emission unless specified.
namespace aldor::scalar {
struct Target;
}
Foam foamEmitScalarOps(Foam, bool finalLowering = false);
Foam foamEmitScalarOps(Foam, const aldor::scalar::Target &,
                       bool finalLowering = true);

struct FoamOpInfo {
        FoamOp                  selector;
        const foamBVal_info    *legacy;
        const FoamOpDescriptor *orthogonal;
        mutable std::string     generatedName;
        const char *
        name() const
        {
                if (legacy)
                        return legacy->str;
                if (!orthogonal->scalarTemplate)
                        return orthogonal->name;
                static const char *prefix[] = {"",    "Bits",    "Int",
                                               "Nat", "Flo",     "Char",
                                               "Mod", "Chain64", "Convert"};
                static const char *suffix[] = {"", "Sat", "Chk", "Rnd"};
                if (foamOpFamily(selector) == 7) {
                        generatedName = std::string(prefix[7]) + "_" +
                                        orthogonal->name +
                                        suffix[foamOpMode(selector)];
                        return generatedName.c_str();
                }
                if (foamOpFamily(selector) == 8) {
                        unsigned operation = foamOpOperation(selector),
                                 destination = 1u << foamOpWidth(selector);
                        if (operation >= 18 && operation <= 25) {
                                unsigned source = 1u << (operation - 18);
                                generatedName =
                                        "Bits" + std::to_string(source) +
                                        "_Trunc" + std::to_string(destination);
                                return generatedName.c_str();
                        }
                        if (operation >= 26 && operation <= 49) {
                                unsigned           conversion = operation - 26,
                                                   kind = conversion / 8,
                                                   source = 1u << (conversion % 8);
                                static const char *sourceNames[] = {
                                        "Int", "Nat", "Nat"};
                                static const char *destinationNames[] = {
                                        "Int", "Nat", "Int"};
                                generatedName = std::string(sourceNames[kind]) +
                                                std::to_string(source) + "To" +
                                                destinationNames[kind] +
                                                std::to_string(destination);
                                return generatedName.c_str();
                        }
                        if (operation >= 50 && operation <= 55) {
                                static const char *names[] = {
                                        "Int16ToFlo32", "Nat16ToFlo32",
                                        "Int16ToFlo64", "Nat16ToFlo64",
                                        "Int32ToFlo64", "Nat32ToFlo64"};
                                return names[operation - 50];
                        }
                        if (operation >= 56 && operation <= 61) {
                                static const char *names[] = {
                                        "Int32ToFlo",  "Nat32ToFlo",
                                        "Int64ToFlo",  "Nat64ToFlo",
                                        "Int128ToFlo", "Nat128ToFlo"};
                                generatedName =
                                        std::string(names[operation - 56]) +
                                        std::to_string(destination);
                                if (foamOpMode(selector) == 3)
                                        generatedName += "Rnd";
                                else if (foamOpMode(selector) == 1)
                                        generatedName += "Sat";
                                return generatedName.c_str();
                        }
                        if (operation == 62)
                                return "Int16ToFlo128";
                        if (operation == 63)
                                return "Nat16ToFlo128";
                }
                if (foamOpFamily(selector) == 4 &&
                    foamOpOperation(selector) >= 23 &&
                    foamOpOperation(selector) <= 31) {
                        unsigned operation = foamOpOperation(selector),
                                 source = 1u << foamOpWidth(selector);
                        if (operation == 23) {
                                generatedName = source == 16 ? "Flo16ToFlo32"
                                                             : "Flo64ToFlo32";
                        }
                        else if (operation >= 24 && operation <= 31) {
                                static const char *destinations[] = {
                                        "Int16", "Nat16", "Int32",  "Nat32",
                                        "Int64", "Nat64", "Int128", "Nat128"};
                                generatedName = "Flo" + std::to_string(source) +
                                                "To" +
                                                destinations[operation - 24];
                        }
                        else
                                return orthogonal->name;
                        if (foamOpMode(selector) == 3)
                                generatedName += "Rnd";
                        else if (foamOpMode(selector) == 1)
                                generatedName += "Sat";
                        else if (foamOpMode(selector) == 2)
                                generatedName += "Chk";
                        return generatedName.c_str();
                }
                if (foamOpFamily(selector) == 4 &&
                    foamOpOperation(selector) >= 51 &&
                    foamOpOperation(selector) <= 54) {
                        static const unsigned destinations[] = {16, 32, 64,
                                                                128};
                        unsigned source = 1u << foamOpWidth(selector);
                        unsigned destination =
                                destinations[foamOpOperation(selector) - 51];
                        generatedName = "Flo" + std::to_string(source) +
                                        "ToFlo" + std::to_string(destination);
                        return generatedName.c_str();
                }
                if (foamOpFamily(selector) == 4 &&
                    (foamOpOperation(selector) == 55 ||
                     foamOpOperation(selector) == 56)) {
                        unsigned width = 1u << foamOpWidth(selector),
                                 operation = foamOpOperation(selector);
                        if (operation == 56)
                                generatedName = "Flo" + std::to_string(width) +
                                                "_BitcastBits" +
                                                std::to_string(width);
                        else
                                generatedName = "Bits" + std::to_string(width) +
                                                "_BitcastFlo" +
                                                std::to_string(width);
                        return generatedName.c_str();
                }
                generatedName = std::string(prefix[foamOpFamily(selector)]) +
                                std::to_string(1u << foamOpWidth(selector)) +
                                "_" + orthogonal->name +
                                suffix[foamOpMode(selector)];
                return generatedName.c_str();
        }
        unsigned
        argumentCount() const
        {
                return legacy ? legacy->argCount : orthogonal->argumentCount;
        }
        unsigned
        resultCount() const
        {
                return legacy ? legacy->retCount : orthogonal->resultCount;
        }
        static FoamOpSlot
        legacySlot(FoamTag type)
        {
                return {type, -1, false,
                        type == FOAM_Bool ? foamScalarBoolType
                                          : FoamScalarType{}};
        }
        FoamOpSlot
        argument(unsigned i) const
        {
                return legacy ? legacySlot(FoamTag(legacy->argTypes[i]))
                              : foamOpResolveSlot(selector,
                                                  orthogonal->arguments[i]);
        }
        FoamOpSlot
        result(unsigned i) const
        {
                return legacy ? legacySlot(FoamTag(legacy->retType == FOAM_NOp
                                                           ? legacy->retTypes[i]
                                                           : legacy->retType))
                              : foamOpResolveSlot(selector,
                                                  orthogonal->results[i]);
        }
        bool
        hasSideEffects() const
        {
                return legacy ? legacy->hasSideFx : orthogonal->hasSideEffects;
        }
        FoamOpException
        exceptions() const
        {
                return legacy ? (foamRepresentationQuery(selector)
                                         ? FoamOpException::CannotRaise
                                         : FoamOpException::Unspecified)
                              : orthogonal->exceptions;
        }
        /* Legacy metadata does not assert backend completeness. */
        FoamOpSupport
        support(FoamOpBackend b) const
        {
                return legacy ? FoamOpSupport::Unknown
                       : orthogonal->scalarTemplate
                               ? foamScalarSupport(selector, b)
                               : orthogonal->backends[unsigned(b)];
        }
};
/* The default registry contains settled scalar signature templates. Explicit
 * registries remain available for independent descriptor tests. Neither path
 * registers opcode names in symCoInfo. Use the view methods to resolve slots;
 * orthogonal->arguments/results are compact width-parameterized templates. */
inline bool
foamOpInfo(unsigned selector, FoamOpInfo &out,
           const FoamOpFamilyInfo *families = nullptr, unsigned count = 0,
           FoamOpParameters parameters = {})
{
        if (selector > 65535 || (count && !families) ||
            (parameters.count && !parameters.values))
                return false;
        if (foamOpLegacy(selector)) {
                out = {FoamOp(selector), &foamBValInfo(selector), nullptr, {}};
                return true;
        }
        unsigned family = foamOpFamily(FoamOp(selector));
        if (!family ||
            (family > FOAM_OP_SCALAR_LAST && family < FOAM_OP_REFERENCE_FIRST))
                return false;
        if (!families && !count && !parameters.count) {
                if (const auto *d = foamScalarOpDescriptor(FoamOp(selector))) {
                        out = {FoamOp(selector), nullptr, d, {}};
                        return true;
                }
        }
        for (unsigned i = 0; i < count; ++i) {
                const auto &f = families[i];
                if (f.family != family || !f.resolve ||
                    !(f.widths & (1u << foamOpWidth(FoamOp(selector)))) ||
                    !(f.modes & (1u << foamOpMode(FoamOp(selector)))))
                        continue;
                const auto *d = f.resolve(FoamOp(selector), parameters);
                if (!d)
                        return false;
                out = {FoamOp(selector), nullptr, d, {}};
                return true;
        }
        return false;
}
// All consumers project hints through the authoritative registry. Old AO
// keeps its exact selectors/signatures. Hint adds one operand; Chain adds
// separate literal identity and position operands to the same mathematics.
inline FoamOp
foamChainBase(FoamOp op)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info) || info.legacy ||
            !info.orthogonal->chain.hinted)
                return op;
        for (unsigned n = 0; n <= FOAM_OP_OPERATION_MASK; ++n) {
                FoamOp base;
                foamOpEncode(foamOpFamily(op), foamOpWidth(op), foamOpMode(op),
                             n, base);
                FoamOpInfo candidate{};
                if (foamOpInfo(base, candidate) && !candidate.legacy &&
                    !candidate.orthogonal->chain.hinted &&
                    (candidate.orthogonal->chain.hintedOperation ==
                             foamOpOperation(op) ||
                     candidate.orthogonal->chain.identifiedOperation ==
                             foamOpOperation(op)))
                        return base;
        }
        return op;
}
inline FoamOp
foamChainHinted(FoamOp op)
{
        FoamOpInfo info{};
        op = foamChainBase(op);
        if (!foamOpInfo(op, info) || info.legacy ||
            info.orthogonal->chain.hintedOperation > FOAM_OP_OPERATION_MASK)
                return op;
        FoamOp result;
        foamOpEncode(foamOpFamily(op), foamOpWidth(op), foamOpMode(op),
                     info.orthogonal->chain.hintedOperation, result);
        return result;
}
// Historical Hint signatures remain unchanged. Chain signatures use distinct
// selectors; their two annotation operands never change the mathematical ABI.
inline unsigned
foamChainAnnotations(const FoamOpInfo &info)
{
        return !info.orthogonal || !info.orthogonal->chain.hinted ? 0
               : info.orthogonal->chain.identified                ? 2
                                                                  : 1;
}
inline FoamOp
foamChainIdentified(FoamOp op)
{
        FoamOpInfo info{};
        op = foamChainBase(op);
        if (!foamOpInfo(op, info) || info.legacy ||
            info.orthogonal->chain.identifiedOperation > FOAM_OP_OPERATION_MASK)
                return op;
        FoamOp result;
        foamOpEncode(foamOpFamily(op), foamOpWidth(op), foamOpMode(op),
                     info.orthogonal->chain.identifiedOperation, result);
        return result;
}
inline FoamOp
foamBuiltinArity(FoamOp op, unsigned argc)
{
        FoamOpInfo info{};
        if (foamOpInfo(op, info) && !info.legacy &&
            !info.orthogonal->chain.hinted) {
                if (argc == info.argumentCount() + 1)
                        return foamChainHinted(op);
                if (argc == info.argumentCount() + 2)
                        return foamChainIdentified(op);
        }
        return op;
}
inline bool
foamOpFromName(const std::string &name, FoamOp &out)
{
        // Parse only canonical generated spellings; do not intern builtin symbols.
        for (unsigned w = 0; w < 8; ++w)
                for (unsigned m = 0; m < 4; ++m)
                        for (unsigned n = 0; n < 64; ++n) {
                                FoamOp op;
                                foamOpEncode(8, w, m, n, op);
                                FoamOpInfo info{};
                                if (foamOpInfo(op, info) &&
                                    name == info.name()) {
                                        out = op;
                                        return true;
                                }
                        }
        auto underscore = name.find('_');
        if (underscore == std::string::npos) {
                for (unsigned w = 0; w < 8; ++w)
                        for (unsigned m = 0; m < 4; ++m)
                                for (unsigned n = 23; n <= 31; ++n) {
                                        FoamOp op;
                                        foamOpEncode(4, w, m, n, op);
                                        FoamOpInfo info{};
                                        if (foamOpInfo(op, info) &&
                                            name == info.name()) {
                                                out = op;
                                                return true;
                                        }
                                }
                for (unsigned w = 0; w < 8; ++w)
                        for (unsigned m = 0; m < 4; ++m)
                                for (unsigned n = 51; n <= 54; ++n) {
                                        FoamOp op;
                                        foamOpEncode(4, w, m, n, op);
                                        FoamOpInfo info{};
                                        if (foamOpInfo(op, info) &&
                                            name == info.name()) {
                                                out = op;
                                                return true;
                                        }
                                }
                return false;
        }
        if (name.rfind("Chain64_", 0) == 0)
                for (unsigned m = 0; m < 4; ++m)
                        for (unsigned n = 0; n < 64; ++n) {
                                FoamOp op;
                                foamOpEncode(7, 6, m, n, op);
                                FoamOpInfo info{};
                                if (foamOpInfo(op, info) &&
                                    name == info.name()) {
                                        out = op;
                                        return true;
                                }
                        }
        for (unsigned w = 0; w < 8; ++w)
                for (unsigned m = 0; m < 4; ++m)
                        for (unsigned n = 55; n <= 56; ++n) {
                                FoamOp op;
                                foamOpEncode(4, w, m, n, op);
                                FoamOpInfo info{};
                                if (foamOpInfo(op, info) &&
                                    name == info.name()) {
                                        out = op;
                                        return true;
                                }
                        }
        static const char *prefix[] = {"",    "Bits",    "Int",
                                       "Nat", "Flo",     "Char",
                                       "Mod", "Chain64", "Convert"};
        for (unsigned f = 1; f <= 8; ++f)
                for (unsigned w = 0; w < 8; ++w) {
                        if (name.substr(0, underscore) !=
                            std::string(prefix[f]) + std::to_string(1u << w))
                                continue;
                        for (unsigned m = 0; m < 4; ++m)
                                for (unsigned n = 0; n < 64; ++n) {
                                        FoamOp op;
                                        foamOpEncode(f, w, m, n, op);
                                        FoamOpInfo info{};
                                        if (foamOpInfo(op, info) &&
                                            name == info.name()) {
                                                out = op;
                                                return true;
                                        }
                                }
                }
        return false;
}
// B41.6d: scope binding, qualified imports and AO-loaded imports must resolve
// the same names. This is a lookup over the existing descriptors, not another
// operation catalogue or a claim about the selected backend's capabilities.
inline bool
foamBuiltinOpFromName(const std::string &name, FoamOp &out)
{
        for (unsigned i = 0; i < unsigned(FOAM_BVAL_LIMIT); ++i)
                if (name == foamBValInfo(i).str) {
                        out = FoamOp(i);
                        return true;
                }
        return foamOpFromName(name, out);
}
bool foamBuiltinForTarget(const std::string &, FoamOp &);
// These names lower to existing structural instructions, not new selectors.
inline bool
foamModernStructuralBuiltin(const std::string &n)
{
        return n == "Arr_New" || n == "Arr_Elt" || n == "Arr_Set" ||
               n == "Arr_Dispose" || n == "Het_Fmt" || n == "Het_New" ||
               n == "Het_Elt" || n == "Het_Set" || n == "Gar_New" ||
               n == "Gar_Header" || n == "Gar_SetHeader" || n == "Gar_Elt" ||
               n == "Gar_Set" || n == "Data_Adapt" || n == "Data_Extract" ||
               n == "Data_ExportAlias";
}
#endif
