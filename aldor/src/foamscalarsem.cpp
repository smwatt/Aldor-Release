/*****************************************************************************
 *
 * foamscalarsem.cpp: B41.1 — Scalar Semantic Foundation. No changes to
 * production optimizers.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.1 — Scalar Semantic Foundation. No changes to production optimizers.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "foamscalarsem.h"
#include <bit>
#include <limits>
#include "foamc_fint.hpp"
#include "foamc_float128_arith.h"
#include "bigint.h"
#include <climits>
#include <cerrno>
#include <cstdlib>
#include <cfenv>
#include <string>

namespace aldor::scalar {
Operation
operation(FoamOp op)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info))
                return Operation::Unknown;
        if (foamOpLegacy(op)) {
                switch (op) {
                case FOAM_BVal_SFixBits:
                case FOAM_BVal_SFloBits:
                        return Operation::RepresentationParameter;
#define OLD(prefix, suffix, meaning)                                           \
        case FOAM_BVal_##prefix##suffix:                                       \
                return Operation::meaning
#define REL(prefix)                                                            \
        OLD(prefix, EQ, EQ);                                                   \
        OLD(prefix, NE, NE);                                                   \
        OLD(prefix, LT, LT);                                                   \
        OLD(prefix, LE, LE)
                        REL(Char);
                        REL(SInt);
                        REL(SFlo);
                        REL(DFlo);
                        REL(BInt);
                        OLD(Bool, EQ, EQ);
                        OLD(Bool, NE, NE);
                        OLD(Bool, Not, Not);
                        OLD(Bool, And, And);
                        OLD(Bool, Or, Or);
                        OLD(Bool, False, Zero);
                        OLD(Bool, True, One);
#define NUM(prefix)                                                            \
        OLD(prefix, Plus, Add);                                                \
        OLD(prefix, Minus, Sub);                                               \
        OLD(prefix, Times, Mul);                                               \
        OLD(prefix, Divide, Div);                                              \
        OLD(prefix, Negate, Neg)
                        NUM(SFlo);
                        NUM(DFlo);
                        OLD(BInt, Plus, Add);
                        OLD(BInt, Minus, Sub);
                        OLD(BInt, Times, Mul);
                        OLD(BInt, Negate, Neg);
                        OLD(BInt, Prev, Prev);
                        OLD(BInt, Next, Next);
                        OLD(BInt, TimesPlus, MulAdd);
                        OLD(BInt, Length, Length);
                        OLD(BInt, ShiftUp, Shl);
                        OLD(BInt, ShiftDn, Shr);
                        OLD(BInt, IsZero, IsZero);
                        OLD(BInt, IsNeg, IsNeg);
                        OLD(BInt, IsPos, IsPos);
                        OLD(BInt, 0, Zero);
                        OLD(BInt, 1, One);
                        OLD(SInt, Plus, Add);
                        OLD(SInt, Minus, Sub);
                        OLD(SInt, Times, Mul);
                        OLD(SInt, Negate, Neg);
                        OLD(SInt, Quo, Quo);
                        OLD(SInt, Rem, Rem);
                        OLD(SInt, IsZero, IsZero);
                        OLD(SInt, IsNeg, IsNeg);
                        OLD(SInt, IsPos, IsPos);
                        OLD(SInt, 0, Zero);
                        OLD(SInt, 1, One);
                        OLD(SInt, Prev, Prev);
                        OLD(SInt, Next, Next);
                        OLD(SInt, TimesPlus, MulAdd);
                        OLD(SInt, IsEven, IsEven);
                        OLD(SInt, IsOdd, IsOdd);
                        OLD(SInt, Mod, Mod);
                        OLD(SInt, Not, Not);
                        OLD(SInt, And, And);
                        OLD(SInt, Or, Or);
                        OLD(SInt, XOr, Xor);
                        OLD(SInt, PlusMod, AddMod);
                        OLD(SInt, MinusMod, SubMod);
                        OLD(SInt, TimesMod, MulMod);
                        OLD(SInt, ShiftUp, Shl);
                        OLD(SInt, ShiftDn, Sar);
                        OLD(Byte, 0, Zero);
                        OLD(Byte, 1, One);
                        OLD(HInt, 0, Zero);
                        OLD(HInt, 1, One);
                        OLD(Char, Space, CharacterConstant);
                        OLD(Char, Newline, CharacterConstant);
                        OLD(Char, Tab, CharacterConstant);
                        OLD(Char, Ord, Ordinal);
                        OLD(Char, Num, Character);
                        OLD(AldorHash32, Combine, HashCombine);
                        OLD(ArrTo, SInt, TextConversion);
                        OLD(ArrTo, BInt, TextConversion);
                        OLD(ArrTo, SFlo, TextConversion);
                        OLD(ArrTo, DFlo, TextConversion);
                        OLD(Ptr, Nil, Zero);
                        OLD(Ptr, IsNil, IsZero);
                        OLD(Ptr, EQ, EQ);
                        OLD(Ptr, NE, NE);
                        OLD(SFlo, 0, Zero);
                        OLD(SFlo, 1, One);
                        OLD(DFlo, 0, Zero);
                        OLD(DFlo, 1, One);
                        OLD(SFlo, IsZero, IsZero);
                        OLD(SFlo, IsNeg, IsNeg);
                        OLD(SFlo, IsPos, IsPos);
                        OLD(DFlo, IsZero, IsZero);
                        OLD(DFlo, IsNeg, IsNeg);
                        OLD(DFlo, IsPos, IsPos);
                        OLD(SFlo, TimesPlus, MulAdd);
                        OLD(DFlo, TimesPlus, MulAdd);
                        OLD(SFlo, Min, SmallestNormal);
                        OLD(DFlo, Min, SmallestNormal);
#undef NUM
#undef REL
#undef OLD
                default:
                        return Operation::Unknown;
                }
        }
        op = foamChainBase(op);
        unsigned family = foamOpFamily(op), n = foamOpOperation(op);
        if (family == 8)
                return Operation::Conversion;
        if (family == 7)
                return Operation::Multiword;
        if (family == 5 && n == 24)
                return Operation::IsValid;
        if ((family == 2 || family == 3) && (n == 29 || n == 30))
                return Operation::ScalarConstant;
        if ((family == 2 || family == 3) && n == 27)
                return Operation::Mul2n;
        if ((family == 2 || family == 3) && n == 28)
                return Operation::Quo2n;
        if (family == 4) {
                if (n == 7)
                        return Operation::Sqrt;
                if (n == 8)
                        return Operation::Next;
                if (n == 9)
                        return Operation::Prev;
                if (n == 10)
                        return Operation::Minimum;
                if (n == 11)
                        return Operation::Maximum;
                if (n == 12)
                        return Operation::Classify;
                if ((n >= 23 && n <= 31) || (n >= 51 && n <= 56))
                        return Operation::Conversion;
                if (n >= 32 && n <= 43)
                        return n == 36 ? Operation::LowestFinite
                                       : Operation::ScalarConstant;
                if (n == 44)
                        return Operation::IsZero;
                if (n == 45)
                        return Operation::IsNeg;
                if (n == 46)
                        return Operation::IsPos;
                if (n >= 47 && n <= 50)
                        return Operation::BitOperation;
        }
        if (family == 1) {
                switch (n) {
                case 0:
                        return Operation::Not;
                case 1:
                        return Operation::And;
                case 2:
                        return Operation::Or;
                case 3:
                        return Operation::Xor;
                case 4:
                        return Operation::BitAndNot;
                case 5:
                        return Operation::BitOrNot;
                case 6:
                        return Operation::Nand;
                case 7:
                        return Operation::Nor;
                case 8:
                        return Operation::Xnor;
                case 9:
                        return Operation::Shl;
                case 10:
                        return Operation::Shr;
                case 11:
                        return Operation::RotL;
                case 12:
                        return Operation::RotR;
                case 32:
                case 33:
                case 34:
                case 35:
                case 36:
                case 37:
                case 38:
                        return Operation::BitOperation;
                case 17:
                        return Operation::EQ;
                case 18:
                        return Operation::NE;
                case 29:
                        return Operation::Zero;
                case 30:
                        return Operation::Ones;
                default:
                        return Operation::Unknown;
                }
        }
        if (family == 2 || family == 3 || family == 4 || family == 5) {
                switch (n) {
                case 0:
                        return family == 5 ? Operation::Unknown
                                           : Operation::Add;
                case 1:
                        return Operation::Sub;
                case 2:
                        return Operation::Mul;
                case 3:
                        return Operation::Div;
                case 4:
                        return Operation::Neg;
                case 5:
                        return Operation::Abs;
                case 6:
                        return family == 4 ? Operation::MulAdd
                                           : Operation::Unknown;
                case 8:
                        return family == 2 || family == 3 ? Operation::Minimum
                                                          : Operation::Unknown;
                case 9:
                        return family == 2 || family == 3 ? Operation::Maximum
                                                          : Operation::Unknown;
                case 10:
                        return family == 2 || family == 3 ? Operation::Quo
                                                          : Operation::Unknown;
                case 11:
                        return family == 2 || family == 3 ? Operation::Rem
                                                          : Operation::Unknown;
                case 12:
                        return family == 2 || family == 3 ? Operation::Mod
                                                          : Operation::Unknown;
                case 16:
                        return Operation::Cmp;
                case 17:
                        return Operation::EQ;
                case 18:
                        return Operation::NE;
                case 19:
                        return Operation::LT;
                case 20:
                        return Operation::LE;
                case 21:
                        return Operation::GT;
                case 22:
                        return Operation::GE;
                case 24:
                        return family == 2 || family == 3 ? Operation::IsZero
                                                          : Operation::Unknown;
                case 25:
                        return family == 2 ? Operation::IsNeg
                                           : Operation::Unknown;
                case 26:
                        return family == 2 ? Operation::IsPos
                                           : Operation::Unknown;
                case 31:
                        return family == 2 || family == 3 ? Operation::Zero
                                                          : Operation::Unknown;
                case 32:
                        return family == 2 || family == 3 ? Operation::One
                                                          : Operation::Unknown;
                case 36:
                        return family == 4 ? Operation::LowestFinite
                                           : Operation::Unknown;
                default:
                        return Operation::Unknown;
                }
        }
        return Operation::Unknown;
}

bool
isPredicate(FoamOp op)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info) || info.resultCount() != 1)
                return false;
        if (info.result(0).type == FOAM_Bool)
                return true;
        if (info.result(0).type != FOAM_Bits1 || foamOpLegacy(op))
                return false;
        // A one-bit bitstring result alone does not make an operation a predicate.
        switch (operation(op)) {
        case Operation::EQ:
        case Operation::NE:
        case Operation::LT:
        case Operation::LE:
        case Operation::GT:
        case Operation::GE:
        case Operation::IsZero:
        case Operation::IsNeg:
        case Operation::IsPos:
                return true;
        default:
                return (foamOpFamily(op) == 4 && foamOpOperation(op) >= 44 &&
                        foamOpOperation(op) <= 50) ||
                       (foamOpFamily(op) == 5 && foamOpOperation(op) == 24);
        }
}

namespace {
bool
isFloat(FoamOp op, const FoamOpInfo &info)
{
        if (!info.argumentCount() && !info.resultCount())
                return false;
        auto type = info.argumentCount() ? info.argument(0).type
                                         : info.result(0).type;
        return type == FOAM_SFlo || type == FOAM_DFlo ||
               (!foamOpLegacy(op) && foamOpFamily(op) == 4);
}
unsigned
width(FoamTag type, Target target)
{
        if (type == FOAM_SInt)
                return target.sintWidth;
        if (foamIsWordRepresentation(type))
                return target.wordWidth;
        if (type == FOAM_Box)
                return target.boxWidth;
        return foamIntrinsicWidth(type);
}
bool
fixedBits(FoamTag type)
{
        return type >= FOAM_Bits1 && type <= FOAM_Bits128;
}
bool
canonicalBool(foamc_bits128 b)
{
        return b.hi == 0 && b.lo <= 1;
}
bool
fits(foamc_bits128 b, unsigned w)
{
        return foamc_valid_width(w) && foamc_equal(b, foamc_normalize(b, w));
}
}

bool
usesFloatingPoint(FoamOp op)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info))
                return false;
        for (unsigned i = 0; i < info.argumentCount() + info.resultCount();
             ++i) {
                auto slot = i < info.argumentCount()
                                    ? info.argument(i)
                                    : info.result(i - info.argumentCount());
                FoamScalarInfo scalar{};
                if (slot.type == FOAM_SFlo || slot.type == FOAM_DFlo ||
                    (foamScalarInfo(slot.scalar, scalar) &&
                     scalar.kind == FoamScalarKind::Flo))
                        return true;
        }
        return false;
}
bool
hasEvaluator(FoamOp op)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info))
                return false;
        if (!foamOpLegacy(op)) {
                if (info.support(FoamOpBackend::Interpreter) !=
                    FoamOpSupport::Implemented)
                        return false;
                unsigned f = foamOpFamily(op), n = foamOpOperation(op),
                         m = foamOpMode(op);
                if (f == 1)
                        return m == 0;
                if (f == 8 || f == 7)
                        return true; // Audited status/explicit conversion branches.
                if (f == 4)
                        return (m == 0 && (n <= 12 || (n >= 16 && n <= 22) ||
                                           (n >= 32 && n <= 56))) ||
                               (n >= 23 && n <= 31);
                if (f != 2 && f != 3 && f != 5)
                        return false;
                if ((f == 2 || f == 3) && m > 2)
                        return false;
                if (f == 5 && m)
                        return false;
        }
        return operation(op) != Operation::Unknown;
}

const char *
refusalName(Refusal reason)
{
        switch (reason) {
        case Refusal::None:
                return "value";
        case Refusal::Arity:
                return "argument-count";
        case Refusal::UnknownOperation:
                return "unclassified-operation";
        case Refusal::Unsupported:
                return "unsupported-by-design";
        case Refusal::NotAudited:
                return "evaluation-not-audited";
        case Refusal::NotConstant:
                return "not-a-literal";
        case Refusal::TypeMismatch:
                return "signature-or-literal-type";
        case Refusal::UnknownWidth:
                return "target-width-required";
        case Refusal::NoncanonicalBool:
                return "noncanonical-boolean";
        case Refusal::Preconditions:
                return "precondition-or-overflow";
        case Refusal::FloatingPoint:
                return "floating-semantics-required";
        case Refusal::ResultEncoding:
                return "portable-literal-encoding-unavailable";
        }
        return "invalid-reason";
}

Refusal
readConstant(Foam f, Constant &out, Target target)
{
        if (!f)
                return Refusal::NotConstant;
        /* A grouping barrier does not change a literal's bits. References
         * and computations below the barrier still fail the literal reader. */
        f = foamSkipNonAssoc(f);
        FoamTag  type = FoamTag(foamTag(f));
        Constant c{type, {}};
        if (fixedBits(type)) {
                unsigned w = width(type, target), bytes = (w + 7) / 8;
                if (foamArgc(f) != bytes)
                        return Refusal::TypeMismatch;
                for (unsigned i = 0; i < bytes; ++i) {
                        AInt byte = foamArgv(f)[i].data;
                        if (byte < 0 || byte > 255)
                                return Refusal::Preconditions;
                        (i < 8 ? c.bits.lo : c.bits.hi) |= std::uint64_t(byte)
                                                           << (8 * (i % 8));
                }
                if (!fits(c.bits, w))
                        return Refusal::Preconditions;
        }
        else if (type == FOAM_Bool) {
                bool value;
                if (!foamBoolConstantValue(f, value))
                        return Refusal::NoncanonicalBool;
                c.bits.lo = value;
        }
        else if (type == FOAM_SFlo || type == FOAM_DFlo) {
                if (foamArgc(f) != 1)
                        return Refusal::TypeMismatch;
                // Exact carrier interchange, not host arithmetic or target FP evaluation.
                static_assert(sizeof(SFloat)==4 && sizeof(DFloat)==8);
                static_assert(std::numeric_limits<SFloat>::is_iec559 && std::numeric_limits<DFloat>::is_iec559);
                c.bits.lo =
                        type == FOAM_SFlo
                                ? std::bit_cast<std::uint32_t>(foamToSFlo(f))
                                : std::bit_cast<std::uint64_t>(foamToDFlo(f));
        }
        else if (type == FOAM_SInt || type == FOAM_HInt || type == FOAM_Word ||
                 type == FOAM_Char || type == FOAM_Byte) {
                if (foamArgc(f) != 1)
                        return Refusal::TypeMismatch;
                unsigned w = width(type, target);
                if (!w)
                        return Refusal::UnknownWidth;
                if (!foamc_valid_width(w) || w > 64)
                        return Refusal::NotAudited;
                AInt value = foamArgv(f)[0].data;
                c.bits = foamc_normalize(foamc_make(std::uint64_t(value),
                                                    value < 0 ? UINT64_MAX : 0),
                                         w);
                // Literal construction is not permission to silently truncate invalid data.
                if (type == FOAM_SInt || type == FOAM_HInt) {
                        auto extended = foamc_sign_extend(c.bits, w, 128);
                        if (extended.lo != std::uint64_t(value) ||
                            extended.hi != (value < 0 ? UINT64_MAX : 0))
                                return Refusal::Preconditions;
                }
                else if (type != FOAM_Word &&
                         (value < 0 ||
                          !fits(foamc_make(std::uint64_t(value), 0), w)))
                        return Refusal::Preconditions;
                else if (type == FOAM_Word && w < 64 &&
                         (value < 0 ||
                          !fits(foamc_make(std::uint64_t(value), 0), w)))
                        return Refusal::Preconditions;
        }
        else
                return Refusal::NotConstant;
        out = c;
        return Refusal::None;
}

Foam
materialize(const Constant &c, Target target)
{
        unsigned w = width(c.carrier, target);
        if (c.carrier == FOAM_Bool)
                return canonicalBool(c.bits) ? foamNewBool(c.bits.lo) : nullptr;
        // Current legacy literal storage is one AInt. A wider target model must
        // decline rather than silently truncate into that host-side storage.
        if ((c.carrier == FOAM_Word || c.carrier == FOAM_SInt) && w > 64)
                return nullptr;
        if (!fits(c.bits, w))
                return nullptr;
        if (fixedBits(c.carrier)) {
                unsigned bytes = (w + 7) / 8;
                Foam     f = foamNewEmpty(c.carrier, bytes);
                for (unsigned i = 0; i < bytes; ++i)
                        foamArgv(f)[i].data =
                                ((i < 8 ? c.bits.lo : c.bits.hi) >>
                                 (8 * (i % 8))) &
                                255;
                return f;
        }
        if (c.carrier == FOAM_SFlo)
                return foamNewSFlo(
                        std::bit_cast<SFloat>(std::uint32_t(c.bits.lo)));
        if (c.carrier == FOAM_DFlo)
                return foamNewDFlo(std::bit_cast<DFloat>(c.bits.lo));
        if (c.carrier == FOAM_SInt || c.carrier == FOAM_HInt ||
            c.carrier == FOAM_Word || c.carrier == FOAM_Char ||
            c.carrier == FOAM_Byte) {
                static_assert(sizeof(AInt)==sizeof(std::uint64_t)); // Current literal storage, not a target word fact.
                auto b = c.carrier == FOAM_SInt || c.carrier == FOAM_HInt
                                 ? foamc_sign_extend(c.bits, w, 64)
                                 : c.bits;
                return foamNew(c.carrier, 1, std::bit_cast<AInt>(b.lo));
        }
        return nullptr;
}

namespace {
Evaluation
single(FoamTag type, foamc_bits128 bits, Target target)
{
        Foam f = materialize({type, bits}, target);
        return f ? Evaluation{Refusal::None, {f}}
                 : Evaluation{width(type, target) ? Refusal::NotAudited
                                                  : Refusal::UnknownWidth};
}
// Ownership of compiler BInts; no new target numerical representation.
class Big {
        BInt value;

      public:
        explicit Big(BInt v = bintCopy(bint0)) : value(v)
        {
        }
        Big(const Big &b) : value(bintCopy(b.value))
        {
        }
        Big(Big &&b) : value(b.value)
        {
                b.value = bintCopy(bint0);
        }
        Big &
        operator=(Big b)
        {
                std::swap(value, b.value);
                return *this;
        }
        ~Big()
        {
                bintFree(value);
        }
        BInt
        get() const
        {
                return value;
        }
};
Big
bigBits(foamc_bits128 bits)
{
        Big n;
        for (int i = 4; i >= 0; --i) {
                Big shifted(bintShift(n.get(), 31));
                Big part(
                        bintNew(long(foamc_shr(bits, unsigned(i * 31), 128).lo &
                                     0x7fffffff)));
                n = Big(bintPlus(shifted.get(), part.get()));
        }
        return n;
}
struct Dyadic {
        Big n;
        int exponent;
};
Dyadic
dyadic(foamc_bits128 f)
{
        unsigned      e = foamc_f128_exponent(f);
        foamc_bits128 significand{f.lo, foamc_f128_fraction_high(f)};
        if (e)
                significand.hi |= UINT64_C(1) << 48;
        Big n = bigBits(significand);
        if (foamc_f128_sign(f))
                n = Big(bintNegate(n.get()));
        return {std::move(n), (e ? int(e) - 16383 : -16382) - 112};
}
bool
sameDyadic(const Dyadic &a, const Dyadic &b)
{
        if (bintIsZero(a.n.get()) || bintIsZero(b.n.get()))
                return bintIsZero(a.n.get()) && bintIsZero(b.n.get());
        if (bintIsNeg(a.n.get()) != bintIsNeg(b.n.get()) ||
            int(bintLength(a.n.get())) + a.exponent !=
                    int(bintLength(b.n.get())) + b.exponent)
                return false;
        int common = std::min(a.exponent, b.exponent);
        Big x(bintShift(a.n.get(), a.exponent - common)),
                y(bintShift(b.n.get(), b.exponent - common));
        return bintEQ(x.get(), y.get());
}
unsigned
floatWidth(const FoamOpSlot &slot)
{
        FoamScalarInfo i{};
        return foamScalarInfo(slot.scalar, i) && i.kind == FoamScalarKind::Flo
                       ? i.width
               : slot.type == FOAM_SFlo ? 32
               : slot.type == FOAM_DFlo ? 64
                                        : 0;
}
foamc_float128_class
floatClass(foamc_bits128 bits, unsigned w)
{
        if (w == 128)
                return foamc_f128_classify(bits);
        unsigned fraction = w == 16   ? 10
                            : w == 32 ? 23
                                      : 52,
                 ebits = w == 16   ? 5
                         : w == 32 ? 8
                                   : 11;
        auto     mask = (UINT64_C(1) << fraction) - 1,
                 exp = (bits.lo >> fraction) & ((UINT64_C(1) << ebits) - 1);
        if (!exp)
                return bits.lo & mask ? FOAMC_F128_SUBNORMAL : FOAMC_F128_ZERO;
        if (exp != ((UINT64_C(1) << ebits) - 1))
                return FOAMC_F128_NORMAL;
        if (!(bits.lo & mask))
                return FOAMC_F128_INFINITY;
        return bits.lo & (UINT64_C(1) << (fraction - 1)) ? FOAMC_F128_QNAN
                                                         : FOAMC_F128_SNAN;
}
foamc_bits128
widen(foamc_bits128 bits, unsigned w)
{
        if (w == 128)
                return bits;
        foamc_bits128 out{};
        foamc_float_bits_to_float128(bits.lo, w, &out);
        return out;
}
Evaluation
floating(FoamOp op, const FoamOpInfo &info, const Constant *a, Target target)
{
        auto     kind = operation(op);
        unsigned w = info.argumentCount() ? floatWidth(info.argument(0))
                                          : floatWidth(info.result(0));
        unsigned n = foamOpLegacy(op) ? UINT_MAX : foamOpOperation(op);
        if (!w)
                return {Refusal::NotAudited};
        auto output = info.result(0).type;
        if (kind == Operation::Neg || kind == Operation::Abs) {
                auto sign = foamc_shl(foamc_make(1, 0), w - 1, w);
                return single(output,
                              kind == Operation::Neg
                                      ? foamc_bit_xor(a[0].bits, sign, w)
                                      : foamc_bit_and(a[0].bits,
                                                      foamc_bit_not(sign, w),
                                                      w),
                              target);
        }
        if (!foamOpLegacy(op) && info.argumentCount() == 0) {
                foamc_result result{};
                auto         status = foamcScalarEvaluate(op, nullptr, result);
                if (status != FOAMC_OK)
                        return {Refusal::FloatingPoint};
                auto bits = output == FOAM_SFlo
                                    ? foamc_make(std::bit_cast<std::uint32_t>(
                                                         result.values[0].f32),
                                                 0)
                            : output == FOAM_DFlo
                                    ? foamc_make(std::bit_cast<std::uint64_t>(
                                                         result.values[0].f64),
                                                 0)
                                    : result.values[0].bits;
                return single(output, bits, target);
        }
        if (foamOpLegacy(op) && info.argumentCount() == 0) {
                if (kind == Operation::Zero)
                        return single(output, {0, 0}, target);
                if (kind == Operation::One)
                        return single(output,
                                      {w == 32 ? UINT64_C(0x3f800000)
                                               : UINT64_C(0x3ff0000000000000),
                                       0},
                                      target);
                if (kind == Operation::SmallestNormal)
                        return single(output,
                                      {w == 32 ? UINT64_C(0x00800000)
                                               : UINT64_C(0x0010000000000000),
                                       0},
                                      target);
                return {Refusal::FloatingPoint};
        }
        if (!foamOpLegacy(op) && (n == 8 || n == 9)) {
                foamc_value args[1]{};
                args[0].bits = a[0].bits;
                foamc_result result{};
                if (foamcScalarEvaluate(op, args, result) != FOAMC_OK)
                        return {Refusal::FloatingPoint};
                return single(output, result.values[0].bits, target);
        }
        auto ca = floatClass(a[0].bits, w),
             cb = info.argumentCount() > 1 ? floatClass(a[1].bits, w)
                                           : FOAMC_F128_ZERO;
        auto x = widen(a[0].bits, w), y = info.argumentCount() > 1
                                                  ? widen(a[1].bits, w)
                                                  : foamc_make(0, 0);
        if (kind == Operation::Classify)
                return single(FOAM_SInt, {std::uint64_t(ca), 0}, target);
        if (!foamOpLegacy(op) && n >= 47 && n <= 50) {
                bool result = n == 47   ? ca <= FOAMC_F128_NORMAL
                              : n == 48 ? ca == FOAMC_F128_INFINITY
                              : n == 49
                                      ? ca >= FOAMC_F128_QNAN
                                      : (w == 128 ? (a[0].bits.hi >> 63)
                                                  : (a[0].bits.lo >> (w - 1)));
                return single(output, {std::uint64_t(result), 0}, target);
        }
        // Native comparison/exception policy for signalling/quiet NaNs is not
        // inferred from host C++; retain those operations until explicitly proved.
        if (ca >= FOAMC_F128_QNAN || cb >= FOAMC_F128_QNAN)
                return {Refusal::FloatingPoint};
        if (kind == Operation::EQ || kind == Operation::NE ||
            kind == Operation::LT || kind == Operation::LE ||
            kind == Operation::GT || kind == Operation::GE ||
            kind == Operation::Cmp || kind == Operation::IsZero ||
            kind == Operation::IsNeg || kind == Operation::IsPos) {
                bool unary = info.argumentCount() == 1;
                int  c = foamc_f128_cmp(x, unary ? foamc_make(0, 0) : y);
                if (kind == Operation::Cmp) {
                        auto raw = foamc_normalize(
                                {std::uint64_t(c), c < 0 ? UINT64_MAX : 0},
                                target.sintWidth);
                        return single(output, raw, target);
                }
                bool result =
                        kind == Operation::EQ || kind == Operation::IsZero
                                ? c == 0
                        : kind == Operation::NE ? c != 0
                        : kind == Operation::LT || kind == Operation::IsNeg
                                ? c < 0
                        : kind == Operation::LE ? c <= 0
                        : kind == Operation::GT || kind == Operation::IsPos
                                ? c > 0
                                : c >= 0;
                return single(output, {std::uint64_t(result), 0}, target);
        }
        if (kind == Operation::Minimum || kind == Operation::Maximum) {
                bool chooseLeft = kind == Operation::Minimum
                                          ? foamc_f128_cmp(x, y) <= 0
                                          : foamc_f128_cmp(x, y) >= 0;
                auto raw = chooseLeft ? a[0].bits : a[1].bits;
                if (ca == FOAMC_F128_ZERO && cb == FOAMC_F128_ZERO)
                        raw = kind == Operation::Minimum
                                      ? foamc_bit_or(a[0].bits, a[1].bits, w)
                                      : foamc_bit_and(a[0].bits, a[1].bits, w);
                return single(output, raw, target);
        }
        if (kind == Operation::Sqrt) {
                if (ca > FOAMC_F128_NORMAL || foamc_f128_is_negative(x))
                        return {Refusal::FloatingPoint};
                auto          candidate = foamc_f128_sqrt(x);
                foamc_bits128 raw = candidate;
                if (w != 128) {
                        std::uint64_t bits = 0;
                        if (foamc_float128_to_float_bits(candidate, w, &bits) !=
                            FOAMC_OK)
                                return {Refusal::FloatingPoint};
                        raw = {bits, 0};
                }
                auto   root = dyadic(widen(raw, w));
                Dyadic square{Big(bintTimes(root.n.get(), root.n.get())),
                              root.exponent * 2};
                if (!sameDyadic(square, dyadic(x)))
                        return {Refusal::FloatingPoint};
                return single(output, raw, target);
        }
        if (ca > FOAMC_F128_NORMAL || cb > FOAMC_F128_NORMAL)
                return {Refusal::FloatingPoint};
        if (kind != Operation::Add && kind != Operation::Sub &&
            kind != Operation::Mul && kind != Operation::Div &&
            kind != Operation::MulAdd)
                return {Refusal::FloatingPoint};
        auto dx = dyadic(x), dy = dyadic(y);
        if (bintIsZero(dx.n.get()))
                dx.exponent = dy.exponent;
        if (bintIsZero(dy.n.get()))
                dy.exponent = dx.exponent;
        Dyadic        exact{Big{}, 0};
        foamc_bits128 candidate{};
        if (kind == Operation::Add || kind == Operation::Sub) {
                // Bound proof work as well as traversal work. Refusal retains the call.
                if (std::abs(dx.exponent - dy.exponent) > 256)
                        return {Refusal::FloatingPoint};
                exact.exponent = std::min(dx.exponent, dy.exponent);
                Big left(bintShift(dx.n.get(), dx.exponent - exact.exponent)),
                        right(bintShift(dy.n.get(),
                                        dy.exponent - exact.exponent));
                exact.n = Big(kind == Operation::Add
                                      ? bintPlus(left.get(), right.get())
                                      : bintMinus(left.get(), right.get()));
                candidate = kind == Operation::Add ? foamc_f128_add(x, y)
                                                   : foamc_f128_sub(x, y);
        }
        else if (kind == Operation::Mul || kind == Operation::MulAdd) {
                exact = {Big(bintTimes(dx.n.get(), dy.n.get())),
                         dx.exponent + dy.exponent};
                candidate = foamc_f128_mul(x, y);
                if (kind == Operation::MulAdd) {
                        if (floatClass(a[2].bits, w) > FOAMC_F128_NORMAL)
                                return {Refusal::FloatingPoint};
                        auto z = widen(a[2].bits, w);
                        auto dz = dyadic(z);
                        if (std::abs(exact.exponent - dz.exponent) > 256)
                                return {Refusal::FloatingPoint};
                        int common = std::min(exact.exponent, dz.exponent);
                        Big left(bintShift(exact.n.get(),
                                           exact.exponent - common)),
                                right(bintShift(dz.n.get(),
                                                dz.exponent - common));
                        exact = {Big(bintPlus(left.get(), right.get())),
                                 common};
                        candidate = foamc_f128_add(candidate, z);
                }
        }
        else {
                if (bintIsZero(dy.n.get()))
                        return {Refusal::FloatingPoint};
                while (!bintBit(dy.n.get(), 0)) {
                        dy.n = Big(bintShift(dy.n.get(), -1));
                        ++dy.exponent;
                }
                BInt remainder = nullptr;
                Big  q(bintDivide(&remainder, dx.n.get(), dy.n.get()));
                Big  rem(remainder);
                if (!bintIsZero(rem.get()))
                        return {Refusal::FloatingPoint};
                exact = {std::move(q), dx.exponent - dy.exponent};
                candidate = foamc_f128_div(x, y);
        }
        foamc_bits128 raw = candidate;
        if (w != 128) {
                std::uint64_t bits = 0;
                if (foamc_float128_to_float_bits(candidate, w, &bits) !=
                    FOAMC_OK)
                        return {Refusal::FloatingPoint};
                raw = {bits, 0};
        }
        if (floatClass(raw, w) > FOAMC_F128_NORMAL ||
            !sameDyadic(exact, dyadic(widen(raw, w))))
                return {Refusal::FloatingPoint};
        // Cancellation-zero sign may depend on an unproved legacy rounding mode.
        if (bintIsZero(exact.n.get()) &&
            (kind == Operation::Add || kind == Operation::Sub ||
             kind == Operation::MulAdd))
                return {Refusal::FloatingPoint};
        return single(output, raw, target);
}
Evaluation
bigInteger(FoamOp op, const FoamOpInfo &info, std::span<const Foam> operands,
           Target target)
{
        for (unsigned i = 0; i < operands.size(); ++i) {
                if (foamTag(operands[i]) != info.argument(i).type)
                        return {Refusal::TypeMismatch};
                if (info.argument(i).type == FOAM_SInt) {
                        Constant c;
                        auto     r = readConstant(operands[i], c, target);
                        if (r != Refusal::None)
                                return {r};
                }
        }
        auto kind = operation(op);
        BInt a = operands.size() ? operands[0]->foamBInt.BIntData : bint0;
        BInt b = operands.size() > 1 && foamTag(operands[1]) == FOAM_BInt
                         ? operands[1]->foamBInt.BIntData
                         : bint0;
        auto result = info.result(0).type;
        if (result == FOAM_Bool) {
                bool yes = kind == Operation::EQ       ? bintEQ(a, b)
                           : kind == Operation::NE     ? bintNE(a, b)
                           : kind == Operation::LT     ? bintLT(a, b)
                           : kind == Operation::LE     ? bintLE(a, b)
                           : kind == Operation::IsZero ? bintIsZero(a)
                           : kind == Operation::IsNeg  ? bintIsNeg(a)
                                                       : bintIsPos(a);
                return {Refusal::None, {foamNewBool(yes)}};
        }
        if (kind == Operation::Length)
                return single(FOAM_SInt, {std::uint64_t(bintLength(a)), 0},
                              target);
        BInt out = nullptr;
        switch (kind) {
        case Operation::Zero:
                out = bintCopy(bint0);
                break;
        case Operation::One:
                out = bintCopy(bint1);
                break;
        case Operation::Neg:
                out = bintNegate(a);
                break;
        case Operation::Prev:
                out = bintMinus(a, bint1);
                break;
        case Operation::Next:
                out = bintPlus(a, bint1);
                break;
        case Operation::Add:
                out = bintPlus(a, b);
                break;
        case Operation::Sub:
                out = bintMinus(a, b);
                break;
        case Operation::Mul:
                out = bintTimes(a, b);
                break;
        case Operation::MulAdd: {
                Big product(bintTimes(a, b));
                out = bintPlus(product.get(), operands[2]->foamBInt.BIntData);
                break;
        }
        case Operation::Shl:
        case Operation::Shr: {
                AInt count = operands[1]->foamSInt.SIntData;
                // The kernel takes int, and shifting its immediate path by negative
                // counts is a historical backend boundary. Keep a bounded pure subset.
                if (count < 0 || count > 65536)
                        return {Refusal::Preconditions};
                out = bintShift(a, kind == Operation::Shl ? int(count)
                                                          : -int(count));
                break;
        }
        default:
                return {Refusal::NotAudited};
        }
        return {Refusal::None, {foamNewBInt(out)}};
}
Evaluation
converted(FoamOp op, const FoamOpInfo &info, const Constant *a, Target target)
{
        unsigned     f = foamOpFamily(op), n = foamOpOperation(op),
                     m = foamOpMode(op);
        foamc_value  args[4]{};
        foamc_result result{};
        for (unsigned i = 0; i < info.argumentCount(); ++i) {
                args[i].bits = a[i].bits;
                if (a[i].carrier == FOAM_SFlo)
                        args[i].f32 = std::bit_cast<float>(
                                std::uint32_t(a[i].bits.lo));
                if (a[i].carrier == FOAM_DFlo)
                        args[i].f64 = std::bit_cast<double>(a[i].bits.lo);
        }
        // These branches are all status-returning bit/integer conversions. The
        // exact small-integer -> native float adapters cannot round or trap.
        if (f != 1 && f != 5 && f != 7 && f != 8 &&
            !((f == 2 || f == 3) && n >= 27 && n <= 30) &&
            !(f == 4 && ((n >= 23 && n <= 31) || (n >= 51 && n <= 56))))
                return {Refusal::NotAudited};
        (void) m;
        if (foamcScalarEvaluate(op, args, result) != FOAMC_OK)
                return {Refusal::Preconditions};
        if (result.count != info.resultCount())
                return {Refusal::TypeMismatch};
        Evaluation out{Refusal::None};
        for (unsigned i = 0; i < result.count; ++i) {
                auto type = info.result(i).type;
                auto bits = type == FOAM_SFlo
                                    ? foamc_make(std::bit_cast<std::uint32_t>(
                                                         result.values[i].f32),
                                                 0)
                            : type == FOAM_DFlo
                                    ? foamc_make(std::bit_cast<std::uint64_t>(
                                                         result.values[i].f64),
                                                 0)
                                    : result.values[i].bits;
                Foam literal = materialize({type, bits}, target);
                if (!literal) {
                        for (Foam previous : out.values())
                                foamFree(previous);
                        return {Refusal::NotAudited};
                }
                out.results[out.count++] = literal;
        }
        return out;
}
}

bool
hasPortableLiteralEncoding(Foam value)
{
        auto tag = foamTag(value);
        if (tag != FOAM_SFlo && tag != FOAM_DFlo)
                return true;
        Constant c;
        if (readConstant(value, c) != Refusal::None)
                return false;
        // The current text/C/hosted emitters do not encode nonfinite native Float
        // literals portably. Bit-carried Flo16/Flo128 have no such restriction.
        return floatClass(c.bits, tag == FOAM_SFlo ? 32 : 64) <=
               FOAMC_F128_NORMAL;
}

// Literal parsing is an existing compatibility boundary, not general floating
// arithmetic. Refuse malformed/dynamic text and any unproved target behavior.
static Evaluation
textConstant(FoamOp op, Foam text, Target target)
{
        struct RestoreErrno {
                int value = errno;
                ~RestoreErrno()
                {
                        errno = value;
                }
        } preserveErrno;
        // Literal strings pass through the established Arr -> Word -> Arr carrier
        // boundary after source-level inlining. Do not unwrap arbitrary casts or
        // dynamic references, and do not assume an unknown Word representation.
        if (foamTag(text) == FOAM_Cast && text->foamCast.type == FOAM_Arr) {
                Foam word = text->foamCast.expr;
                if (foamTag(word) == FOAM_Cast &&
                    word->foamCast.type == FOAM_Word) {
                        if (!target.wordWidth)
                                return {Refusal::UnknownWidth};
                        text = word->foamCast.expr;
                }
        }
        if (foamTag(text) != FOAM_Arr)
                return {Refusal::NotConstant};
        if (text->foamArr.baseType != FOAM_Char)
                return {Refusal::TypeMismatch};
        if (!target.asciiCharacters)
                return {Refusal::NotAudited};
        int n = foamArgc(text) - 1;
        // Char literal encoding has an implicit terminator (as in generated C
        // strings). Explicit final NUL is also accepted; embedded NUL is refused.
        if (n && text->foamArr.eltv[n - 1] == 0)
                --n;
        if (!n)
                return {Refusal::Preconditions};
        std::string literal;
        for (int i = 0; i < n; ++i) {
                const auto c = text->foamArr.eltv[i];
                if (c <= 0 || c > 127)
                        return {Refusal::Preconditions};
                literal += char(c);
        }
        std::size_t pos = 0;
        bool        negative = false;
        if (literal[pos] == '-' || literal[pos] == '+')
                negative = literal[pos++] == '-';
        if (pos == literal.size())
                return {Refusal::Preconditions};
        if (op == FOAM_BVal_ArrToSInt) {
                unsigned w = target.sintWidth;
                if (!w)
                        return {Refusal::UnknownWidth};
                if (w > 64)
                        return {Refusal::NotAudited};
                unsigned radix = 10;
                auto     mark = literal.find('r', pos);
                // Runtime radix syntax places the sign on the whole part. Plain
                // signed decimal literals use the ordinary leading sign.
                if (mark != std::string::npos) {
                        if (pos || mark == 0 || mark > 2)
                                return {Refusal::Preconditions};
                        radix = 0;
                        for (std::size_t i = 0; i < mark; ++i) {
                                if (literal[i] < '0' || literal[i] > '9')
                                        return {Refusal::Preconditions};
                                radix = 10 * radix + unsigned(literal[i] - '0');
                        }
                        if (radix < 2 || radix > 36)
                                return {Refusal::Preconditions};
                        pos = mark + 1;
                        if (pos < literal.size() &&
                            (literal[pos] == '-' || literal[pos] == '+'))
                                negative = literal[pos++] == '-';
                }
                if (pos == literal.size())
                        return {Refusal::Preconditions};
                std::uint64_t value = 0, limit = (UINT64_C(1) << (w - 1)) -
                                                 (negative ? 0 : 1);
                for (; pos < literal.size(); ++pos) {
                        unsigned char c = literal[pos];
                        unsigned digit = c >= '0' && c <= '9'   ? c - '0'
                                         : c >= 'a' && c <= 'z' ? c - 'a' + 10
                                         : c >= 'A' && c <= 'Z' ? c - 'A' + 10
                                                                : 36;
                        if (digit >= radix || digit > limit ||
                            value > (limit - digit) / radix)
                                return {Refusal::Preconditions};
                        value = value * radix + digit;
                }
                return single(
                        FOAM_SInt,
                        foamc_normalize(
                                {negative ? UINT64_C(0) - value : value, 0}, w),
                        target);
        }
        if (op == FOAM_BVal_ArrToBInt) {
                for (std::size_t i = pos; i < literal.size(); ++i)
                        if (literal[i] < '0' || literal[i] > '9')
                                return {Refusal::Preconditions};
                Big value(bintFrString(literal.data() + pos));
                return {Refusal::None,
                        {foamNewBInt(negative ? bintNegate(value.get())
                                              : bintCopy(value.get()))}};
        }
        // Prove an exact decimal dyadic before using the native parser. Inexact
        // decimals retain their runtime rounding/exception behavior (e.g.0.1).
        std::string digits;
        int         fractional = 0, exponent = 0;
        bool        point = false;
        for (; pos < literal.size(); ++pos) {
                char c = literal[pos];
                if (c >= '0' && c <= '9') {
                        digits += c;
                        if (point)
                                ++fractional;
                }
                else if (c == '.' && !point)
                        point = true;
                else
                        break;
        }
        if (digits.empty())
                return {Refusal::Preconditions};
        if (pos < literal.size() &&
            (literal[pos] == 'e' || literal[pos] == 'E')) {
                ++pos;
                bool minus = false;
                if (pos < literal.size() &&
                    (literal[pos] == '+' || literal[pos] == '-'))
                        minus = literal[pos++] == '-';
                auto begin = pos;
                for (; pos < literal.size() && literal[pos] >= '0' &&
                       literal[pos] <= '9';
                     ++pos) {
                        exponent = 10 * exponent + literal[pos] - '0';
                        if (exponent > 128)
                                return {Refusal::Preconditions};
                }
                if (pos == begin)
                        return {Refusal::Preconditions};
                if (minus)
                        exponent = -exponent;
        }
        exponent -= fractional;
        if (pos != literal.size() || exponent < -128 || exponent > 128)
                return {Refusal::Preconditions};
        Big number(bintFrString(digits.data())), five(bintNew(5)),
                ten(bintNew(10));
        for (int i = 0; i < exponent; ++i)
                number = Big(bintTimes(number.get(), ten.get()));
        for (int i = 0; i < -exponent; ++i) {
                BInt remainder = nullptr;
                Big  quotient(bintDivide(&remainder, number.get(), five.get()));
                Big  rem(remainder);
                if (!bintIsZero(rem.get()))
                        return {Refusal::FloatingPoint};
                number = std::move(quotient);
        }
        if (negative)
                number = Big(bintNegate(number.get()));
        Dyadic exact{std::move(number), std::min(0, exponent)};
        // Preserve compiler errno and floating environment even on a refused
        // overflow/subnormal result; never execute a compiler-side FP trap.
        std::fenv_t environment;
        if (std::feholdexcept(&environment))
                return {Refusal::FloatingPoint};
        int saved = errno;
        errno = 0;
        char         *end = nullptr;
        double        value = std::strtod(literal.c_str(), &end);
        foamc_bits128 bits{};
        unsigned      w = op == FOAM_BVal_ArrToSFlo ? 32 : 64;
        if (w == 32)
                bits.lo = std::bit_cast<std::uint32_t>(float(value));
        else
                bits.lo = std::bit_cast<std::uint64_t>(value);
        bool parsed = errno == 0 && end == literal.c_str() + literal.size();
        errno = saved;
        std::fesetenv(&environment);
        if (!parsed || floatClass(bits, w) > FOAMC_F128_NORMAL ||
            !sameDyadic(exact, dyadic(widen(bits, w))))
                return {Refusal::FloatingPoint};
        return single(w == 32 ? FOAM_SFlo : FOAM_DFlo, bits, target);
}

Evaluation
evaluate(FoamOp op, std::span<const Foam> operands, Target target)
{
        FoamOpInfo info{};
        if (!foamOpInfo(op, info))
                return {Refusal::UnknownOperation, {}};
        if (!foamOpLegacy(op) && info.support(FoamOpBackend::Interpreter) !=
                                         FoamOpSupport::Implemented)
                return {Refusal::Unsupported, {}};
        if (info.orthogonal && info.orthogonal->chain.hinted) {
                if (operands.size() != info.argumentCount())
                        return {Refusal::Arity, {}};
                Constant hint;
                Refusal  status = readConstant(operands.back(), hint, target);
                if (status != Refusal::None)
                        return {status, {}};
                if (hint.carrier != FOAM_Bits2)
                        return {Refusal::TypeMismatch, {}};
                return evaluate(foamChainBase(op),
                                operands.first(operands.size() -
                                               foamChainAnnotations(info)),
                                target);
        }
        if (!hasEvaluator(op))
                return {usesFloatingPoint(op) ? Refusal::FloatingPoint
                                              : Refusal::NotAudited,
                        {}};
        if (operands.size() != info.argumentCount())
                return {Refusal::Arity, {}};
        if (foamRepresentationQuery(op)) {
                AInt value;
                if (!foamRepresentationParameter(op, target, value))
                        return {Refusal::UnknownWidth};
                return single(FOAM_SInt, foamc_make(value, 0), target);
        }
        if (operation(op) == Operation::TextConversion)
                return textConstant(op, operands[0], target);
        // All supported signatures fit these bounds; do not assume a scalar result.
        if (operands.size() > 4 || info.resultCount() > 3)
                return {Refusal::NotAudited, {}};
        if (foamOpLegacy(op) &&
            (info.result(0).type == FOAM_BInt ||
             (info.argumentCount() && info.argument(0).type == FOAM_BInt)))
                return bigInteger(op, info, operands, target);
        if (foamOpLegacy(op) &&
            (info.result(0).type == FOAM_Ptr ||
             (info.argumentCount() && info.argument(0).type == FOAM_Ptr))) {
                for (Foam f : operands)
                        if (foamTag(f) != FOAM_Nil)
                                return {Refusal::NotAudited};
                if (operation(op) == Operation::Zero)
                        return {Refusal::None, {foamNewNil()}};
                return {Refusal::None,
                        {foamNewBool(operation(op) != Operation::NE)}};
        }
        Constant args[4]{};
        for (unsigned i = 0; i < operands.size(); ++i) {
                Refusal refusal = readConstant(operands[i], args[i], target);
                if (refusal != Refusal::None)
                        return {refusal, {}};
                if (args[i].carrier != info.argument(i).type)
                        return {Refusal::TypeMismatch, {}};
        }
        if (!foamOpLegacy(op) &&
            (foamOpFamily(op) == 1 || foamOpFamily(op) == 5 ||
             foamOpFamily(op) == 7 || foamOpFamily(op) == 8 ||
             ((foamOpFamily(op) == 2 || foamOpFamily(op) == 3) &&
              foamOpOperation(op) >= 27 && foamOpOperation(op) <= 30) ||
             (foamOpFamily(op) == 4 && operation(op) == Operation::Conversion)))
                return converted(op, info, args, target);
        if (usesFloatingPoint(op))
                return floating(op, info, args, target);
        auto     kind = operation(op);
        FoamTag  operandType = info.argumentCount() ? info.argument(0).type
                                                    : info.result(0).type;
        unsigned w = width(operandType, target);
        if (operandType == FOAM_Bool)
                w = 1; // Logical domain only; storage is still symbolic Word.
        if (!w)
                return {Refusal::UnknownWidth, {}};
        if (!foamc_valid_width(w) || (operandType == FOAM_SInt && w > 64))
                return {Refusal::NotAudited, {}};
        foamc_bits128    values[3]{};
        auto             a = args[0].bits, b = args[1].bits;
        foamc_signedness sign =
                operandType == FOAM_SInt ||
                                (!foamOpLegacy(op) && foamOpFamily(op) == 2)
                        ? FOAMC_SIGNED
                        : FOAMC_UNSIGNED;
        foamc_status status = FOAMC_OK;
        if (kind == Operation::CharacterConstant) {
                if (!target.asciiCharacters)
                        return {Refusal::NotAudited};
                return single(FOAM_Char,
                              {op == FOAM_BVal_CharSpace ? 32u
                               : op == FOAM_BVal_CharTab ? 9u
                                                         : 10u,
                               0},
                              target);
        }
        if (kind == Operation::Ordinal)
                return single(FOAM_SInt, a, target);
        if (kind == Operation::Character) {
                if (a.hi || a.lo > 127)
                        return {Refusal::Preconditions};
                return single(FOAM_Char, a, target);
        }
        if (kind == Operation::HashCombine) {
                if (target.sintWidth < 32)
                        return {target.sintWidth ? Refusal::NotAudited
                                                 : Refusal::UnknownWidth};
                std::uint32_t v = (std::uint32_t(a.lo) ^ std::uint32_t(b.lo)) *
                                  UINT32_C(16777619);
                auto bits = foamc_sign_extend({v, 0}, 32, target.sintWidth);
                return single(FOAM_SInt, bits, target);
        }
        if (kind == Operation::AddMod || kind == Operation::SubMod ||
            kind == Operation::MulMod) {
                auto m = args[2].bits;
                // Portable, reduced nonnegative subset; do not choose among legacy
                // signed-remainder/hosted-mod policies on negative intermediate values.
                if (foamc_compare(a, {0, 0}, w, FOAMC_SIGNED) < 0 ||
                    foamc_compare(b, {0, 0}, w, FOAMC_SIGNED) < 0 ||
                    foamc_compare(m, {0, 0}, w, FOAMC_SIGNED) <= 0 ||
                    foamc_compare(a, m, w, FOAMC_UNSIGNED) >= 0 ||
                    foamc_compare(b, m, w, FOAMC_UNSIGNED) >= 0 ||
                    (kind == Operation::SubMod &&
                     foamc_compare(a, b, w, FOAMC_UNSIGNED) < 0))
                        return {Refusal::Preconditions};
                foamc_arithmetic_result value{};
                auto st = kind == Operation::AddMod
                                  ? foamc_integer_add(a, b, w, FOAMC_SIGNED,
                                                      FOAMC_CHECKED, &value)
                          : kind == Operation::SubMod
                                  ? foamc_integer_sub(a, b, w, FOAMC_SIGNED,
                                                      FOAMC_CHECKED, &value)
                                  : foamc_integer_mul(a, b, w, FOAMC_SIGNED,
                                                      FOAMC_CHECKED, &value);
                if (st != FOAMC_OK || value.overflow)
                        return {Refusal::Preconditions};
                foamc_div_result d{};
                if (foamc_integer_div(value.value, m, w, FOAMC_SIGNED, &d) !=
                    FOAMC_OK)
                        return {Refusal::Preconditions};
                return single(FOAM_SInt, d.remainder, target);
        }
        if (kind == Operation::IsEven || kind == Operation::IsOdd)
                return single(
                        FOAM_Bool,
                        {kind == Operation::IsOdd ? (a.lo & 1) : !(a.lo & 1),
                         0},
                        target);
        if (kind == Operation::Shl || kind == Operation::Sar) {
                if (b.hi || b.lo >= w)
                        return {Refusal::Preconditions};
                if (kind == Operation::Sar &&
                    foamc_compare(a, {0, 0}, w, FOAMC_SIGNED) < 0)
                        return {Refusal::Preconditions};
                auto bits = kind == Operation::Shl
                                    ? foamc_shl(a, unsigned(b.lo), w)
                                    : foamc_shr(a, unsigned(b.lo), w);
                // Legacy signed left shift is defined only when nonnegative and in range.
                if (kind == Operation::Shl &&
                    (foamc_compare(a, {0, 0}, w, FOAMC_SIGNED) < 0 ||
                     !foamc_equal(foamc_shr(bits, unsigned(b.lo), w), a) ||
                     foamc_compare(bits, {0, 0}, w, FOAMC_SIGNED) < 0))
                        return {Refusal::Preconditions};
                return single(FOAM_SInt, bits, target);
        }
        if (kind == Operation::SmallestNormal ||
            kind == Operation::LowestFinite) {
                values[0].lo =
                        kind == Operation::SmallestNormal
                                ? (w == 32 ? UINT64_C(0x00800000)
                                           : UINT64_C(0x0010000000000000))
                                : (w == 32 ? UINT64_C(0xff7fffff)
                                           : UINT64_C(0xffefffffffffffff));
        }
        else if (!foamOpLegacy(op) && foamOpFamily(op) == 8) {
                unsigned n = foamOpOperation(op),
                         dw = width(info.result(0).type, target);
                values[0] = n <= 17 ? (n < 10 ? foamc_sign_extend(a, w, dw)
                                              : foamc_zero_extend(a, w, dw))
                                    : foamc_normalize(a, dw);
        }
        else if (kind == Operation::Zero)
                values[0] = foamc_make(0, 0);
        else if (kind == Operation::One)
                values[0] = foamc_make(1, 0);
        else if (kind == Operation::Ones)
                values[0] = foamc_mask(w);
        else if (kind == Operation::Not)
                values[0] = foamc_bit_not(a, w);
        else if (kind == Operation::And)
                values[0] = foamc_bit_and(a, b, w);
        else if (kind == Operation::Or)
                values[0] = foamc_bit_or(a, b, w);
        else if (kind == Operation::Xor)
                values[0] = foamc_bit_xor(a, b, w);
        else if (kind == Operation::Cmp || kind == Operation::Minimum ||
                 kind == Operation::Maximum) {
                int c = foamc_compare(a, b, w, sign);
                if (kind == Operation::Cmp) {
                        if (!target.sintWidth)
                                return {Refusal::UnknownWidth};
                        values[0] = foamc_normalize(
                                {std::uint64_t(c), c < 0 ? UINT64_MAX : 0},
                                target.sintWidth);
                }
                else
                        values[0] = (kind == Operation::Minimum ? (c <= 0)
                                                                : (c >= 0))
                                            ? a
                                            : b;
        }
        else if (kind == Operation::EQ || kind == Operation::NE ||
                 kind == Operation::LT || kind == Operation::LE ||
                 kind == Operation::GT || kind == Operation::GE ||
                 kind == Operation::IsZero || kind == Operation::IsNeg ||
                 kind == Operation::IsPos) {
                bool unary = kind == Operation::IsZero ||
                             kind == Operation::IsNeg ||
                             kind == Operation::IsPos;
                int c = foamc_compare(a, unary ? foamc_make(0, 0) : b, w, sign);
                bool yes = kind == Operation::EQ || kind == Operation::IsZero
                                   ? c == 0
                           : kind == Operation::NE ? c != 0
                           : kind == Operation::LT || kind == Operation::IsNeg
                                   ? c < 0
                           : kind == Operation::LE ? c <= 0
                           : kind == Operation::GT || kind == Operation::IsPos
                                   ? c > 0
                                   : c >= 0;
                values[0].lo = yes;
        }
        else if (kind == Operation::Div || kind == Operation::Quo ||
                 kind == Operation::Rem) {
                foamc_div_result d{};
                status = foamc_integer_div(a, b, w, sign, &d);
                values[0] = kind == Operation::Rem ? d.remainder : d.quotient;
                if (kind == Operation::Div)
                        values[1] = d.remainder;
        }
        else if (kind == Operation::Mod)
                status = foamc_integer_mod(a, b, w, sign, &values[0]);
        else {
                foamc_arithmetic_result result{};
                // Native legacy signed overflow has no portable wrap contract. Refuse it.
                auto mode = foamOpLegacy(op)      ? FOAMC_CHECKED
                            : foamOpMode(op) == 1 ? FOAMC_SATURATE
                            : foamOpMode(op) == 2 ? FOAMC_CHECKED
                                                  : FOAMC_WRAP;
                if (kind == Operation::Prev || kind == Operation::Next) {
                        status = kind == Operation::Prev
                                         ? foamc_integer_sub(a, {1, 0}, w, sign,
                                                             FOAMC_CHECKED,
                                                             &result)
                                         : foamc_integer_add(a, {1, 0}, w, sign,
                                                             FOAMC_CHECKED,
                                                             &result);
                }
                else if (kind == Operation::MulAdd) {
                        status = foamc_integer_mul(a, b, w, sign, FOAMC_CHECKED,
                                                   &result);
                        if (result.overflow)
                                return {Refusal::Preconditions};
                        if (status == FOAMC_OK)
                                status = foamc_integer_add(
                                        result.value, args[2].bits, w, sign,
                                        FOAMC_CHECKED, &result);
                }
                else if (kind == Operation::Add)
                        status =
                                foamc_integer_add(a, b, w, sign, mode, &result);
                else if (kind == Operation::Sub)
                        status =
                                foamc_integer_sub(a, b, w, sign, mode, &result);
                else if (kind == Operation::Mul)
                        status =
                                foamc_integer_mul(a, b, w, sign, mode, &result);
                else if (kind == Operation::Neg)
                        status = foamc_integer_neg(a, w, sign, mode, &result);
                else if (kind == Operation::Abs)
                        status = foamc_integer_abs(a, w, sign, mode, &result);
                else
                        return {Refusal::NotAudited, {}};
                if (foamOpLegacy(op) && result.overflow)
                        return {Refusal::Preconditions, {}};
                values[0] = result.value;
                if (!foamOpLegacy(op) && foamOpMode(op) == 2) {
                        values[0] = result.overflow ? foamc_make(0, 0)
                                                    : result.value;
                        values[1].lo =
                                !result.overflow; // Existing checked tuple is (value, success).
                }
        }
        if (status != FOAMC_OK)
                return {Refusal::Preconditions, {}};
        Evaluation out{Refusal::None, {}};
        for (unsigned i = 0; i < info.resultCount(); ++i) {
                Foam f = materialize({info.result(i).type, values[i]}, target);
                if (!f) {
                        for (Foam old : out.values())
                                foamFree(old);
                        return {width(info.result(i).type, target)
                                        ? Refusal::TypeMismatch
                                        : Refusal::UnknownWidth,
                                {}};
                }
                out.results[out.count++] = f;
        }
        return out;
}

bool
conditionValue(Foam f, bool &out)
{
        if (f)
                f = foamSkipNonAssoc(f);
        if (foamBoolConstantValue(f, out))
                return true;
        if (!f || foamTag(f) != FOAM_Cast || f->foamCast.type != FOAM_Bool)
                return false;
        Constant c;
        if (readConstant(foamSkipNonAssoc(f->foamCast.expr), c) !=
                    Refusal::None ||
            c.carrier != FOAM_Bits1)
                return false;
        out = c.bits.lo == 1;
        return true;
}

Evaluation
convert(FoamTag destination, Foam f, Target target)
{
        Constant c;
        Refusal  refusal = readConstant(f, c, target);
        if (refusal != Refusal::None)
                return {refusal};
        bool logicalSource = c.carrier == FOAM_Bool || c.carrier == FOAM_Bits1;
        bool logicalDestination =
                destination == FOAM_Bool || destination == FOAM_Bits1;
        if (destination == FOAM_Bool && fixedBits(c.carrier))
                return single(
                        FOAM_Bool,
                        {std::uint64_t(c.bits.lo != 0 || c.bits.hi != 0), 0},
                        target);
        if (c.carrier == FOAM_Bool && fixedBits(destination))
                return single(destination, c.bits, target);
        bool canonicalBoundary =
                (logicalSource &&
                 (logicalDestination || destination == FOAM_Word ||
                  destination == FOAM_SInt)) ||
                ((c.carrier == FOAM_Word || c.carrier == FOAM_SInt) &&
                 logicalDestination && canonicalBool(c.bits));
        if (canonicalBoundary)
                return single(destination, c.bits, target);
        bool signedSource = c.carrier == FOAM_SInt || c.carrier == FOAM_HInt;
        if (c.carrier == FOAM_Char && fixedBits(destination)) {
                if (!target.asciiCharacters)
                        return {Refusal::NotAudited};
                return single(
                        destination,
                        foamc_normalize(c.bits, width(destination, target)),
                        target);
        }
        bool bitSource = fixedBits(c.carrier);
        if (!signedSource && !bitSource && c.carrier != FOAM_Word)
                return {Refusal::NotAudited};
        unsigned sw = width(c.carrier, target), dw = width(destination, target);
        if (!sw || !dw)
                return {Refusal::UnknownWidth};
        if (!foamc_valid_width(sw) || !foamc_valid_width(dw))
                return {Refusal::NotAudited};
        if (destination == FOAM_HInt || destination == FOAM_Byte) {
                // Only the common exact range: native truncation and hosted checked
                // narrowing do not define one portable out-of-range legacy policy.
                auto wide = signedSource ? foamc_sign_extend(c.bits, sw, 128)
                                         : foamc_zero_extend(c.bits, sw, 128);
                if (!signedSource && (wide.hi >> 63))
                        return {Refusal::Preconditions};
                auto min = destination == FOAM_HInt
                                   ? foamc_make(UINT64_C(0xffffffffffff8000),
                                                UINT64_MAX)
                                   : foamc_make(0, 0);
                auto max =
                        foamc_make(destination == FOAM_HInt ? 32767 : 255, 0);
                if (foamc_compare(wide, min, 128, FOAMC_SIGNED) < 0 ||
                    foamc_compare(wide, max, 128, FOAMC_SIGNED) > 0)
                        return {Refusal::Preconditions};
                return single(destination, foamc_normalize(wide, dw), target);
        }
        if (!fixedBits(destination) && destination != FOAM_Word &&
            destination != FOAM_SInt)
                return {Refusal::NotAudited};
        // Casts follow carrier transport, not the logical Int/Nat conversion BCalls.
        // Native legacy SInt first packs into Word; HInt first packs unsigned-short.
        // A wider Bits carrier zero-extends that packed value, never an invented
        // sign extension beyond the transport word.
        if (fixedBits(destination) && c.carrier == FOAM_SInt) {
                if (!target.wordWidth)
                        return {Refusal::UnknownWidth};
                if (!foamc_valid_width(target.wordWidth) ||
                    target.wordWidth > 64)
                        return {Refusal::NotAudited};
                auto packed = foamc_sign_extend(c.bits, sw, target.wordWidth);
                return single(destination,
                              foamc_zero_extend(packed, target.wordWidth, dw),
                              target);
        }
        if (fixedBits(destination) && c.carrier == FOAM_HInt)
                return single(destination, foamc_zero_extend(c.bits, sw, dw),
                              target);
        auto bits = signedSource ? foamc_sign_extend(c.bits, sw, dw)
                                 : foamc_zero_extend(c.bits, sw, dw);
        return single(destination, bits, target);
}

bool
selectIndex(Foam f, unsigned labels, unsigned &out, Target target)
{
        if (f)
                f = foamSkipNonAssoc(f);
        if (f && foamTag(f) == FOAM_Cast && f->foamCast.type == FOAM_SInt) {
                if (!target.sintWidth)
                        return false;
                Constant c;
                if (readConstant(foamSkipNonAssoc(f->foamCast.expr), c,
                                 target) != Refusal::None ||
                    !fixedBits(c.carrier) || !fits(c.bits, target.sintWidth) ||
                    foamc_compare(c.bits,
                                  foamc_shr(foamc_mask(target.sintWidth), 1,
                                            target.sintWidth),
                                  target.sintWidth, FOAMC_UNSIGNED) > 0 ||
                    c.bits.hi || c.bits.lo >= labels)
                        return false;
                out = unsigned(c.bits.lo);
                return true;
        }
        Constant c;
        if (readConstant(f, c, target) != Refusal::None ||
            (c.carrier != FOAM_SInt && !fixedBits(c.carrier)) ||
            (c.carrier == FOAM_SInt &&
             foamc_compare(c.bits, foamc_make(0, 0), target.sintWidth,
                           FOAMC_SIGNED) < 0) ||
            c.bits.hi || c.bits.lo >= labels)
                return false;
        out = unsigned(c.bits.lo);
        return true;
}

bool
selfDivisionIsOne(FoamOp op, bool finite, bool nonzero,
                  bool exceptionsPreserved)
{
        FoamOpInfo info{};
        return foamOpInfo(op, info) && isFloat(op, info) &&
               operation(op) == Operation::Div && finite && nonzero &&
               exceptionsPreserved;
}
} // namespace aldor::scalar
