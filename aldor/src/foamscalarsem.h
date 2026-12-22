/*****************************************************************************
 *
 * foamscalarsem.h: B41.1 — Scalar Semantic Foundation. Compiler utilities,
 * not a runtime ABI.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.1 — Scalar Semantic Foundation. Compiler utilities, not a runtime ABI.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#ifndef ALDOR_FOAMSCALARSEM_H
#define ALDOR_FOAMSCALARSEM_H
#include "foamop.h"
#include "foamc_core.h"
#include <span>
#include <array>
#include <initializer_list>

namespace aldor::scalar {
// Target is shared with the core FOAM representation queries.
enum class Operation {
        Unknown,
        Not,
        And,
        Or,
        Xor,
        Add,
        Sub,
        Mul,
        Div,
        Neg,
        Abs,
        Quo,
        Rem,
        Mod,
        Cmp,
        EQ,
        NE,
        LT,
        LE,
        GT,
        GE,
        IsZero,
        IsNeg,
        IsPos,
        Zero,
        One,
        Ones,
        SmallestNormal,
        LowestFinite,
        Conversion,
        Prev,
        Next,
        MulAdd,
        IsEven,
        IsOdd,
        Shl,
        Shr,
        Sar,
        RotL,
        RotR,
        BitAndNot,
        BitOrNot,
        Nand,
        Nor,
        Xnor,
        Minimum,
        Maximum,
        Length,
        CharacterConstant,
        Ordinal,
        Character,
        HashCombine,
        ScalarConstant,
        BitOperation,
        AddMod,
        SubMod,
        MulMod,
        IsValid,
        Mul2n,
        Quo2n,
        Multiword,
        Sqrt,
        Classify,
        TextConversion,
        RepresentationParameter
};
Operation operation(FoamOp);
bool      isPredicate(
        FoamOp); // Result domain; not proof of canonical foreign payloads.
bool usesFloatingPoint(FoamOp);
bool hasPortableLiteralEncoding(Foam);
bool hasEvaluator(
        FoamOp); // Whitelisted evaluator, not a second support registry.
enum class Refusal {
        None,
        UnknownOperation,
        Unsupported,
        NotAudited,
        Arity,
        NotConstant,
        TypeMismatch,
        UnknownWidth,
        NoncanonicalBool,
        Preconditions,
        FloatingPoint,
        ResultEncoding
};
const char *refusalName(Refusal);
// Exact carrier bits. The existing operation signature supplies signedness and
// interpretation, e.g. a Bits32 carrier can hold Int32, Nat32 or Char32.
struct Constant {
        FoamTag       carrier = FOAM_NOp;
        foamc_bits128 bits{};
};
Refusal readConstant(Foam, Constant &, Target = {});
Foam    materialize(const Constant &,
                    Target = {}); // nullptr if not representable.
// Successful results are fresh literals owned by the caller; refusal owns none.
struct Evaluation {
        Refusal refusal;
        // Audited kernels return at most three values. No extra heap allocation for
        // the result container; FOAM literal ownership stays with the caller.
        std::array<Foam, 3> results{};
        unsigned            count = 0;
        Evaluation(Refusal r, std::initializer_list<Foam> literals = {})
            : refusal(r)
        {
                assert(literals.size()<=results.size());
                for (Foam f : literals)
                        results[count++] = f;
        }
        std::span<const Foam>
        values() const
        {
                return {results.data(), count};
        }
};
Evaluation evaluate(FoamOp, std::span<const Foam>, Target = {});
Evaluation convert(FoamTag destination, Foam, Target = {});
bool       conditionValue(Foam, bool &);
bool       selectIndex(Foam, unsigned labelCount, unsigned &, Target = {});
// Value identity only: callers must separately preserve operand evaluation.
// The legacy ffold option does not prove relaxed floating-point semantics.
bool selfDivisionIsOne(FoamOp, bool finite, bool nonzero,
                       bool exceptionsPreserved);
}
#endif
