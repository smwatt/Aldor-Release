/*****************************************************************************
 *
 * foamscalar.h: Scalar type descriptions, independent of legacy
 * node/builtin ordinals.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Scalar type descriptions, independent of legacy node/builtin ordinals.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#ifndef ALDOR_FOAMSCALAR_H
#define ALDOR_FOAMSCALAR_H
#include "foam.h"
#include <cstdint>
#include <string>
// Flo denotes IEEE binary16/32/64/128, not bfloat16 or ad hoc minifloats.
enum class FoamScalarKind : unsigned {
        Unknown,
        Bits,
        Int,
        Nat,
        Flo,
        Char,
        Word,
        Bool
};
// Version 29 metadata: u16 little endian. Fixed-width families encode kind in
// bits 3+ and log2(width) in 0..2. Word/Bool retain opaque historical identities.
struct FoamScalarType {
        std::uint16_t code = 0;
};
// B41.0a: these identities do not specify a word width. Preserve existing codes,
// FOAM tags and selectors while resolving width from an explicit target fact.
inline constexpr FoamScalarType foamScalarWordType{0x36};
inline constexpr FoamScalarType foamScalarBoolType{0x3e};
struct FoamScalarInfo {
        FoamScalarType type;
        FoamScalarKind kind;
        unsigned
                width; // Zero for target-dependent types when no target is supplied.
        FoamTag carrier; // Computational tag, not proof of a target's physical ABI.
        std::string name;
};
inline bool
foamScalarInfo(FoamScalarType t, FoamScalarInfo &out,
               unsigned targetWordWidth = 0)
{
        if (t.code == foamScalarBoolType.code ||
            t.code == foamScalarWordType.code) {
                bool logical = t.code == foamScalarBoolType.code;
                out = {t, logical ? FoamScalarKind::Bool : FoamScalarKind::Word,
                       targetWordWidth, logical ? FOAM_Bool : FOAM_Word,
                       logical ? "Bool" : "Word"};
                return true;
        }
        unsigned k = t.code >> 3, w = t.code & 7;
        if (k < 1 || k > 5 || (k == 4 && w < 4) || (k == 5 && w != 5))
                return false;
        static const char *prefix[] = {"", "Bits", "Int", "Nat", "Flo", "Char"};
        FoamTag            carrier = FoamTag(FOAM_Bits1 + w);
        if (k == 4)
                carrier = w == 4   ? FOAM_Bits16
                          : w == 5 ? FOAM_SFlo
                          : w == 6 ? FOAM_DFlo
                          : w == 7 ? FOAM_Bits128
                                   : FOAM_NOp;
        out = {t, FoamScalarKind(k), 1u << w, carrier,
               std::string(prefix[k]) + std::to_string(1u << w)};
        return true;
}
inline bool
foamScalarFromName(const std::string &name, FoamScalarType &out)
{
        if (name == "Bool") {
                out = foamScalarBoolType;
                return true;
        }
        if (name == "Word") {
                out = foamScalarWordType;
                return true;
        }
        for (unsigned k = 1; k <= 5; ++k)
                for (unsigned w = 0; w < 8; ++w) {
                        FoamScalarInfo i;
                        FoamScalarType t{std::uint16_t(k * 8 + w)};
                        if (foamScalarInfo(t, i) && i.name == name) {
                                out = t;
                                return true;
                        }
                }
        return false;
}
// B41.0a: width coincidence never turns a fixed Bits type into Word.
// Physical ABI compatibility remains a separate backend question.
inline bool
foamScalarUsesWord(FoamScalarType type)
{
        FoamScalarInfo info;
        return foamScalarInfo(type, info) &&
               foamIsWordRepresentation(info.carrier);
}
// Source machine names reuse the existing carrier descriptions. W aliases
// require explicit target facts; neither word nor floating width is host sizeof.
inline FoamTag
foamMachineCarrier(std::string name, unsigned wordBits = 0,
                   unsigned floatBits = 0)
{
        if (name == "ChainHint" || name == "ChainPosition")
                return FOAM_Bits2; // Closed optimization enumeration.
        if (name == "HostEnvironment")
                return FOAM_Bits8; // B41.7a distinct enum view.

        if (name == "IntW" || name == "NatW") {
                if (wordBits != 16 && wordBits != 32 && wordBits != 64 &&
                    wordBits != 128)
                        return FOAM_LIMIT;
                name = name.substr(0, 3) + std::to_string(wordBits);
        }
        if (name == "FloW") {
                if (floatBits != 16 && floatBits != 32 && floatBits != 64 &&
                    floatBits != 128)
                        return FOAM_LIMIT;
                name = "Flo" + std::to_string(floatBits);
        }
        FoamScalarType type{};
        FoamScalarInfo info{};
        if (foamScalarFromName(name, type) &&
            foamScalarInfo(type, info, wordBits))
                return info.carrier;
        if (name == "Box" || name == "Pair")
                return FOAM_Box;
        if (name == "Arr")
                return FOAM_Arr;
        if (name == "Het")
                return FOAM_RRec;
        if (name == "Gar")
                return FOAM_TR;
        if (name == "Rec")
                return FOAM_Rec;
        return FOAM_LIMIT;
}
#endif
