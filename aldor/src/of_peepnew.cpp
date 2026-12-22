/*****************************************************************************
 *
 * of_peepnew.cpp: B41.4 — New Peephole Optimizer. Explicit families, no
 * rewriting language.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.4 — New Peephole Optimizer. Explicit families, no rewriting language.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axlphase.h"
#include "of_peepnew.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "foamc_float16.h"
#include "foamc_float.h"
#include "foamc_float128.h"
#include "foamc_char.h"
#include <algorithm>
#include <unordered_map>
#include <optional>

namespace {
using namespace aldor::scalar;
using Family = PeepNewFamily;
struct Call {
        Foam       tree;
        FoamOpInfo info{};
        Operation  kind = Operation::Unknown;
        bool       valid = false;
        explicit Call(Foam f) : tree(f)
        {
                if (foamTag(f) != FOAM_BCall ||
                    !foamOpInfo(f->foamBCall.op, info) ||
                    foamArgc(f) != int(info.argumentCount() + 1))
                        return;
                if (!info.legacy && info.support(FoamOpBackend::Interpreter) !=
                                            FoamOpSupport::Implemented)
                        return;
                valid = true;
                kind = operation(info.selector);
        }
        Foam
        arg(unsigned i) const
        {
                return tree->foamBCall.argv[i];
        }
        bool
        legacy() const
        {
                return info.legacy != nullptr;
        }
        unsigned
        mode() const
        {
                return legacy() ? 0 : foamOpMode(info.selector);
        }
        bool
        floating() const
        {
                if (!valid || !info.argumentCount())
                        return false;
                auto           s = info.argument(0);
                FoamScalarInfo scalar{};
                return s.type == FOAM_SFlo || s.type == FOAM_DFlo ||
                       (foamScalarInfo(s.scalar, scalar) &&
                        scalar.kind == FoamScalarKind::Flo);
        }
        bool
        integer() const
        {
                if (!valid || !info.argumentCount())
                        return false;
                if (legacy())
                        return info.argument(0).type == FOAM_SInt ||
                               info.argument(0).type == FOAM_BInt;
                return foamOpFamily(info.selector) == 2 ||
                       foamOpFamily(info.selector) == 3;
        }
        bool
        bitwise() const
        {
                return valid &&
                       ((!legacy() && foamOpFamily(info.selector) == 1) ||
                        info.selector == FOAM_BVal_SIntNot ||
                        info.selector == FOAM_BVal_SIntAnd ||
                        info.selector == FOAM_BVal_SIntOr ||
                        info.selector == FOAM_BVal_SIntXOr);
        }
};
bool
relation(Operation k)
{
        return k == Operation::EQ || k == Operation::NE || k == Operation::LT ||
               k == Operation::LE || k == Operation::GT || k == Operation::GE;
}
bool
gcd(const Call &c)
{
        return c.valid && (c.info.selector == FOAM_BVal_SIntGcd ||
                           c.info.selector == FOAM_BVal_BIntGcd);
}
// Existing registry validates every constructed selector. This inverse is only
// selector construction, not another semantic/support table.
bool
related(const Call &c, Operation kind, FoamOp &op)
{
        if (!c.valid)
                return false;
        if (!c.legacy()) {
                unsigned n;
                switch (kind) {
                case Operation::Add:
                        n = 0;
                        break;
                case Operation::Sub:
                        n = 1;
                        break;
                case Operation::Neg:
                        n = 4;
                        break;
                case Operation::EQ:
                        n = 17;
                        break;
                case Operation::NE:
                        n = 18;
                        break;
                case Operation::LT:
                        n = 19;
                        break;
                case Operation::LE:
                        n = 20;
                        break;
                case Operation::GT:
                        n = 21;
                        break;
                case Operation::GE:
                        n = 22;
                        break;
                case Operation::IsZero:
                        n = 24;
                        break;
                case Operation::IsNeg:
                        n = 25;
                        break;
                case Operation::IsPos:
                        n = 26;
                        break;
                default:
                        return false;
                }
                if (foamOpFamily(c.info.selector) == 4) {
                        if (kind == Operation::IsZero)
                                n = 44;
                        else if (kind == Operation::IsNeg)
                                n = 45;
                        else if (kind == Operation::IsPos)
                                n = 46;
                }
                unsigned mode = kind == Operation::Add ||
                                                kind == Operation::Sub ||
                                                kind == Operation::Neg
                                        ? c.mode()
                                        : 0;
                if (!foamOpEncode(foamOpFamily(c.info.selector),
                                  foamOpWidth(c.info.selector), mode, n, op))
                        return false;
        }
        else {
                auto type = c.info.argument(0).type;
#define OLD(K, S)                                                              \
        case Operation::K:                                                     \
                if (type == FOAM_SInt)                                         \
                        op = FOAM_BVal_SInt##S;                                \
                else if (type == FOAM_BInt)                                    \
                        op = FOAM_BVal_BInt##S;                                \
                else                                                           \
                        return false;                                          \
                break
                switch (kind) {
#define ARITH(K, S)                                                            \
        case Operation::K:                                                     \
                if (type == FOAM_SInt)                                         \
                        op = FOAM_BVal_SInt##S;                                \
                else if (type == FOAM_BInt)                                    \
                        op = FOAM_BVal_BInt##S;                                \
                else if (type == FOAM_SFlo)                                    \
                        op = FOAM_BVal_SFlo##S;                                \
                else if (type == FOAM_DFlo)                                    \
                        op = FOAM_BVal_DFlo##S;                                \
                else                                                           \
                        return false;                                          \
                break
                        ARITH(Add, Plus);
                        ARITH(Sub, Minus);
                        ARITH(Neg, Negate);
#undef ARITH
                        OLD(Next, Next);
                        OLD(Prev, Prev);
#define PRED(K)                                                                \
        case Operation::K:                                                     \
                if (type == FOAM_SInt)                                         \
                        op = FOAM_BVal_SInt##K;                                \
                else if (type == FOAM_BInt)                                    \
                        op = FOAM_BVal_BInt##K;                                \
                else if (type == FOAM_SFlo)                                    \
                        op = FOAM_BVal_SFlo##K;                                \
                else if (type == FOAM_DFlo)                                    \
                        op = FOAM_BVal_DFlo##K;                                \
                else                                                           \
                        return false;                                          \
                break
                        PRED(IsZero);
                        PRED(IsNeg);
                        PRED(IsPos);
#undef PRED
#undef OLD
#define REL(K)                                                                 \
        case Operation::K:                                                     \
                if (type == FOAM_SInt)                                         \
                        op = FOAM_BVal_SInt##K;                                \
                else if (type == FOAM_BInt)                                    \
                        op = FOAM_BVal_BInt##K;                                \
                else if (type == FOAM_Char)                                    \
                        op = FOAM_BVal_Char##K;                                \
                else if (type == FOAM_Bool)                                    \
                        op = FOAM_BVal_Bool##K;                                \
                else if (type == FOAM_SFlo)                                    \
                        op = FOAM_BVal_SFlo##K;                                \
                else if (type == FOAM_DFlo)                                    \
                        op = FOAM_BVal_DFlo##K;                                \
                else                                                           \
                        return false;                                          \
                break
                        REL(EQ);
                        REL(NE);
#undef REL
                case Operation::LT:
                        if (type == FOAM_SInt)
                                op = FOAM_BVal_SIntLT;
                        else if (type == FOAM_BInt)
                                op = FOAM_BVal_BIntLT;
                        else if (type == FOAM_Char)
                                op = FOAM_BVal_CharLT;
                        else if (type == FOAM_SFlo)
                                op = FOAM_BVal_SFloLT;
                        else if (type == FOAM_DFlo)
                                op = FOAM_BVal_DFloLT;
                        else
                                return false;
                        break;
                default:
                        return false;
                }
        }
        FoamOpInfo info{};
        unsigned   arity = kind == Operation::Add || kind == Operation::Sub ||
                                           kind == Operation::Neg
                                   ? c.info.resultCount()
                                   : 1;
        return foamOpInfo(op, info) && operation(op) == kind &&
               info.resultCount() == arity;
}
class Peephole {
        Foam          prog, formats;
        Target        target;
        PeepNewStats &stats;
        bool          changed = false, foldFloats;
        // Only queried compound operands are memoized. Atom identities allocate
        // no scratch table. Postorder processing makes kept-subtree facts stable.
        struct Proofs {
                std::optional<bool> total, canonical;
        };
        mutable std::unordered_map<
                std::uintptr_t, Proofs, std::hash<std::uintptr_t>,
                std::equal_to<std::uintptr_t>,
                StoRootAllocator<std::pair<const std::uintptr_t, Proofs>>>
                proofs;
        void
        releaseExcept(Foam f, Foam first, Foam second)
        {
                if (!f || f == first || f == second)
                        return;
                proofs.erase(reinterpret_cast<std::uintptr_t>(f.asPointer()));
                foamIter(f, arg, {
                        releaseExcept(*arg, first, second);
                        *arg = nullptr;
                });
                foamFree(f);
        }
        Foam
        replace(Foam old, Foam value, Family family, Foam first = nullptr,
                Foam second = nullptr)
        {
                if (!value || old == value)
                        return old;
                foamPos(value) = foamPos(old);
                releaseExcept(old, first, second);
                changed = true;
                ++stats.rewritten;
                ++stats.families[unsigned(family)];
                return value;
        }
        Foam
        typeConstant(FoamTag type, int n) const
        {
                if (type == FOAM_BInt)
                        return foamNewBInt(bintNew(n));
                if (type == FOAM_SInt)
                        return foamNewSInt(n);
                if (type == FOAM_Bool)
                        return n == 0 || n == 1 ? foamNewBool(n) : nullptr;
                return materialize(
                        {type, n == -1 ? foamc_mask(foamFixedBitWidth(type))
                                       : foamc_make(unsigned(n), 0)},
                        target);
        }
        bool
        value(Foam f, int n) const
        {
                if (foamTag(f) == FOAM_BInt)
                        return bintEQ(f->foamBInt.BIntData, bintNew(n));
                if (foamTag(f) == FOAM_SInt)
                        return f->foamSInt.SIntData == n;
                Constant c;
                if (readConstant(f, c, target) != Refusal::None)
                        return false;
                auto expected =
                        n == -1 ? foamc_mask(foamFixedBitWidth(c.carrier))
                                : foamc_make(unsigned(n), 0);
                return c.bits.lo == expected.lo && c.bits.hi == expected.hi;
        }
        bool
        canonicalBool(Foam f) const
        {
                bool value;
                int  tag = foamTag(f);
                if (tag == FOAM_Bool)
                        return foamBoolConstantValue(f, value);
                if (tag == FOAM_Loc || tag == FOAM_Par || tag == FOAM_Glo ||
                    tag == FOAM_Lex || tag == FOAM_Const)
                        return false;
                auto key = reinterpret_cast<std::uintptr_t>(f.asPointer());
                if (auto found = proofs.find(key);
                    found != proofs.end() && found->second.canonical)
                        return *found->second.canonical;
                bool result = computeCanonicalBool(f);
                proofs[key].canonical = result;
                stats.totalCachePeak =
                        std::max(stats.totalCachePeak, proofs.size());
                return result;
        }
        bool
        computeCanonicalBool(Foam f) const
        {
                if (foamTag(f) == FOAM_NonAssoc)
                        return canonicalBool(f->foamNonAssoc.expr);
                if (foamTag(f) == FOAM_Cast && f->foamCast.type == FOAM_Bool)
                        return foamExprType(f->foamCast.expr, prog, formats,
                                            nullptr, nullptr,
                                            nullptr) == FOAM_Bits1;
                Call c(f);
                if (!c.valid || c.info.resultCount() != 1 ||
                    c.info.result(0).type != FOAM_Bool)
                        return false;
                if (c.kind == Operation::And || c.kind == Operation::Or)
                        return canonicalBool(c.arg(0)) &&
                               canonicalBool(c.arg(1));
                return relation(c.kind) || c.kind == Operation::Not ||
                       c.kind == Operation::IsZero ||
                       c.kind == Operation::IsNeg || c.kind == Operation::IsPos;
        }
        bool
        validCharacter(Foam f) const
        {
                Constant c;
                if (readConstant(f, c, target) == Refusal::None &&
                    c.carrier == FOAM_Bits32)
                        return foamc_char32_valid(uint32_t(c.bits.lo));
                Call mask(f);
                if (mask.valid && mask.info.selector && !mask.legacy() &&
                    foamOpFamily(mask.info.selector) == 1 &&
                    foamOpWidth(mask.info.selector) == 5 &&
                    mask.kind == Operation::And) {
                        for (unsigned side : {0u, 1u})
                                if (readConstant(mask.arg(side), c, target) ==
                                            Refusal::None &&
                                    c.bits.lo <= 0xd7ff && !c.bits.hi)
                                        return true;
                }
                return false;
        }
        bool
        total(Foam f) const
        {
                ++stats.totalQueries;
                int tag = foamTag(f);
                if (foamIsScalarLiteralTag(tag) || tag == FOAM_BInt ||
                    tag == FOAM_Nil || tag == FOAM_Loc || tag == FOAM_Par ||
                    tag == FOAM_Glo || tag == FOAM_Lex || tag == FOAM_Const ||
                    tag == FOAM_Env)
                        return true;
                auto key = reinterpret_cast<std::uintptr_t>(f.asPointer());
                if (auto found = proofs.find(key);
                    found != proofs.end() && found->second.total)
                        return *found->second.total;
                bool result = computeTotal(f);
                proofs[key].total = result;
                stats.totalCachePeak =
                        std::max(stats.totalCachePeak, proofs.size());
                return result;
        }
        bool
        computeTotal(Foam f) const
        {
                int tag = foamTag(f);
                if (foamIsScalarLiteralTag(tag) || tag == FOAM_BInt ||
                    tag == FOAM_Nil || tag == FOAM_Loc || tag == FOAM_Par ||
                    tag == FOAM_Glo || tag == FOAM_Lex || tag == FOAM_Const ||
                    tag == FOAM_Env)
                        return true;
                if (tag == FOAM_NonAssoc)
                        return total(f->foamNonAssoc.expr);
                Call c(f);
                if (!c.valid || c.floating())
                        return false;
                if (!c.legacy() && foamOpFamily(c.info.selector) == 5 &&
                    relation(c.kind))
                        for (unsigned i = 0; i < c.info.argumentCount(); ++i)
                                if (!validCharacter(c.arg(i)))
                                        return false;
                bool safe = relation(c.kind) || c.kind == Operation::IsZero ||
                            c.kind == Operation::IsNeg ||
                            c.kind == Operation::IsPos;
                if (c.bitwise())
                        safe = c.kind == Operation::Not ||
                               c.kind == Operation::And ||
                               c.kind == Operation::Or ||
                               c.kind == Operation::Xor;
                safe = safe ||
                       (!c.info.hasSideEffects() &&
                        c.info.exceptions() == FoamOpException::CannotRaise);
                if (c.integer() &&
                    (!c.legacy() || c.info.argument(0).type == FOAM_BInt))
                        safe = safe || c.kind == Operation::Add ||
                               c.kind == Operation::Sub ||
                               c.kind == Operation::Mul ||
                               c.kind == Operation::Neg;
                if (c.info.selector == FOAM_BVal_BoolNot ||
                    c.info.selector == FOAM_BVal_BoolAnd ||
                    c.info.selector == FOAM_BVal_BoolOr)
                        safe = true;
                if (!safe)
                        return false;
                foamIter(f, arg, {
                        if (!total(*arg))
                                return false;
                });
                return true;
        }
        bool
        equalValue(Foam a, Foam b) const
        {
                return total(a) && total(b) && foamEqual(a, b);
        }
        bool
        nonnegativeBound(Foam f, foamc_bits128 &bound) const
        {
                if (foamTag(f) == FOAM_SInt && f->foamSInt.SIntData >= 0) {
                        bound = foamc_make(f->foamSInt.SIntData, 0);
                        return true;
                }
                Call c(f);
                if (c.valid && c.info.selector == FOAM_BVal_SIntAnd) {
                        for (unsigned i : {0u, 1u})
                                if (foamTag(c.arg(i)) == FOAM_SInt &&
                                    c.arg(i)->foamSInt.SIntData >= 0) {
                                        bound = foamc_make(
                                                c.arg(i)->foamSInt.SIntData, 0);
                                        return true;
                                }
                }
                return false;
        }
        bool
        finite(Foam f, const Call &context) const
        {
                unsigned w =
                        context.legacy()
                                ? (context.info.argument(0).type == FOAM_SFlo
                                           ? 32
                                           : 64)
                                : 1u << foamOpWidth(context.info.selector);
                Constant v;
                if (readConstant(f, v, target) == Refusal::None) {
                        int  cl = w == 16   ? foamc_f16_classify(
                                                      uint16_t(v.bits.lo))
                                  : w == 32 ? foamc_f32_classify_bits(
                                                      uint32_t(v.bits.lo))
                                  : w == 64 ? foamc_f64_classify_bits(v.bits.lo)
                                            : int(foamc_f128_classify(
                                                      {v.bits.lo, v.bits.hi}));
                        bool ordinary =
                                w == 128 ? (cl == FOAMC_F128_ZERO ||
                                            cl == FOAMC_F128_SUBNORMAL ||
                                            cl == FOAMC_F128_NORMAL)
                                         : (cl == FOAMC_FLOAT_CLASS_ZERO ||
                                            cl == FOAMC_FLOAT_CLASS_SUBNORMAL ||
                                            cl == FOAMC_FLOAT_CLASS_NORMAL);
                        return ordinary;
                }
                Call c(f);
                if (!c.valid || c.info.resultCount() != 1)
                        return false;
                // Only total integer->float conversions whose entire input range is
                // finite establish this proof. Their rounding/evaluation is retained.
                if (!c.legacy() && c.kind == Operation::Conversion &&
                    c.info.exceptions() == FoamOpException::CannotRaise) {
                        FoamScalarInfo source{}, result{};
                        return foamScalarInfo(c.info.argument(0).scalar,
                                              source) &&
                               foamScalarInfo(c.info.result(0).scalar,
                                              result) &&
                               result.kind == FoamScalarKind::Flo &&
                               result.width == w &&
                               (source.kind == FoamScalarKind::Int ||
                                source.kind == FoamScalarKind::Nat) &&
                               source.width - (source.kind == FoamScalarKind::
                                                                       Int
                                                       ? 1u
                                                       : 0u) <=
                                       (w == 16   ? 15u
                                        : w == 32 ? 127u
                                        : w == 64 ? 1023u
                                                  : 16383u);
                }
                return target.sintWidth && target.sintWidth <= 64 &&
                       (c.info.selector == FOAM_BVal_SIntToSFlo ||
                        c.info.selector == FOAM_BVal_SIntToDFlo);
        }
        bool
        floatOne(Foam f, const Call &c) const
        {
                Constant v;
                if (readConstant(f, v, target) != Refusal::None)
                        return false;
                unsigned w =
                        c.legacy() ? (c.info.argument(0).type == FOAM_SFlo ? 32
                                                                           : 64)
                                   : 1u << foamOpWidth(c.info.selector);
                return v.bits.lo == (w == 16   ? 0x3c00u
                                     : w == 32 ? 0x3f800000u
                                     : w == 64 ? 0x3ff0000000000000ULL
                                               : 0) &&
                       v.bits.hi == (w == 128 ? 0x3fff000000000000ULL : 0);
        }
        Foam
        call(FoamOp op, Foam a, Foam b = nullptr) const
        {
                return b ? foamNew(FOAM_BCall, 3, op, a, b)
                         : foamNew(FOAM_BCall, 2, op, a);
        }
        Foam
        identity(Foam f, const Call &c, Foam a, Family family)
        {
                if (c.info.result(0).type !=
                    foamExprType(a, prog, formats, nullptr, nullptr, nullptr))
                        return f;
                if (c.info.resultCount() == 1)
                        return replace(f, a, family, a);
                // Checked arithmetic identities cannot fail; Div additionally returns
                // a remainder. No primary value is mistaken for a transport spill slot.
                bool checked = !c.legacy() && c.mode() == 2;
                if (c.info.resultCount() != 2 ||
                    (!checked && c.kind != Operation::Div))
                        return f;
                auto extra =
                        typeConstant(c.info.result(1).type, checked ? 1 : 0);
                if (!extra)
                        return f;
                return replace(f, foamNew(FOAM_Values, 2, a, extra), family, a);
        }
        Foam
        constant(Foam f, const Call &c, int n, Family family)
        {
                for (unsigned i = 0; i < c.info.argumentCount(); ++i)
                        if (!total(c.arg(i)))
                                return f;
                auto v = typeConstant(c.info.result(0).type, n);
                if (!v)
                        return f;
                if (c.info.resultCount() > 1) {
                        if (c.info.resultCount() != 2 || c.legacy() ||
                            c.mode() != 2) {
                                foamFree(v);
                                return f;
                        }
                        v = foamNew(FOAM_Values, 2, v,
                                    typeConstant(c.info.result(1).type, 1));
                }
                return replace(f, v, family);
        }
        Foam
        logical(Foam f, const Call &c)
        {
                if (c.info.argumentCount() == 0 && c.legacy() &&
                    (c.kind == Operation::Zero || c.kind == Operation::One) &&
                    c.info.result(0).type == FOAM_Bool)
                        return replace(f, foamNewBool(c.kind == Operation::One),
                                       Family::Logical);
                bool boolean = c.legacy() && c.info.resultCount() == 1 &&
                               c.info.result(0).type == FOAM_Bool;
                if (!boolean && !c.bitwise())
                        return f;
                if (c.info.argumentCount() == 1 && c.kind == Operation::Not) {
                        if (boolean || c.bitwise()) {
                                auto computed = literalEvaluation(
                                        f, c, Family::Logical);
                                if (computed != f)
                                        return computed;
                        }
                        Call inner(c.arg(0));
                        if (inner.valid &&
                            inner.info.selector == c.info.selector &&
                            (c.bitwise() || canonicalBool(inner.arg(0))))
                                return replace(f, inner.arg(0), Family::Logical,
                                               inner.arg(0));
                        Foam compared = c.arg(0);
                        bool converted = foamTag(compared) == FOAM_Cast &&
                                         compared->foamCast.type == FOAM_Bool;
                        if (converted)
                                compared = compared->foamCast.expr;
                        Call pred(compared);
                        if (pred.valid && pred.info.argumentCount() == 2 &&
                            relation(pred.kind)) {
                                Operation inverse = pred.kind == Operation::EQ
                                                            ? Operation::NE
                                                    : pred.kind == Operation::NE
                                                            ? Operation::EQ
                                                    : pred.kind == Operation::LT
                                                            ? Operation::GE
                                                    : pred.kind == Operation::LE
                                                            ? Operation::GT
                                                    : pred.kind == Operation::GT
                                                            ? Operation::LE
                                                            : Operation::LT;
                                FoamOp    op;
                                if ((!pred.floating() ||
                                     (finite(pred.arg(0), pred) &&
                                      finite(pred.arg(1), pred))) &&
                                    related(pred, inverse, op)) {
                                        Foam next = call(op, pred.arg(0),
                                                         pred.arg(1));
                                        if (converted)
                                                next = foamNewCast(FOAM_Bool,
                                                                   next);
                                        return replace(f, next, Family::Logical,
                                                       pred.arg(0),
                                                       pred.arg(1));
                                }
                                // Legacy <= lacks a greater-than selector. Swap only when both
                                // operands have no effects/traps; a pure mutable read alone is insufficient.
                                if (pred.legacy() &&
                                    (!pred.floating() ||
                                     (finite(pred.arg(0), pred) &&
                                      finite(pred.arg(1), pred))) &&
                                    pred.kind == Operation::LE &&
                                    total(pred.arg(0)) && total(pred.arg(1)) &&
                                    related(pred, Operation::LT, op))
                                        return replace(f,
                                                       call(op, pred.arg(1),
                                                            pred.arg(0)),
                                                       Family::Logical,
                                                       pred.arg(0),
                                                       pred.arg(1));
                        }
                        return f;
                }
                if (c.info.argumentCount() == 2 && !c.legacy() && c.bitwise()) {
                        auto special = complementedBits(f, c);
                        if (special != f)
                                return special;
                }
                if (c.info.argumentCount() != 2 ||
                    (c.kind != Operation::And && c.kind != Operation::Or &&
                     c.kind != Operation::Xor))
                        return f;
                for (unsigned side : {0u, 1u}) {
                        auto literal = c.arg(side), other = c.arg(1 - side);
                        bool identityValue =
                                c.kind == Operation::And
                                        ? (boolean ? value(literal, 1)
                                                   : value(literal, -1))
                                        : value(literal, 0);
                        if (identityValue && (!boolean || canonicalBool(other)))
                                return identity(f, c, other, Family::Logical);
                        bool absorbing =
                                c.kind == Operation::And
                                        ? value(literal, 0)
                                        : c.kind == Operation::Or &&
                                                  (boolean ? value(literal, 1)
                                                           : value(literal,
                                                                   -1));
                        if (absorbing && total(other) &&
                            (!boolean || c.kind == Operation::And ||
                             canonicalBool(other)))
                                return replace(f, foamCopy(literal),
                                               Family::Logical);
                }
                if (equalValue(c.arg(0), c.arg(1)))
                        return c.kind == Operation::Xor
                                       ? constant(f, c, 0, Family::Logical)
                               : (!boolean || canonicalBool(c.arg(0)))
                                       ? identity(f, c, c.arg(0),
                                                  Family::Logical)
                                       : f;
                return f;
        }
        Foam
        complementedBits(Foam f, const Call &c)
        {
                // These operations are admitted bitstring operations, not Boolean
                // normalization. Each return preserves the surviving input once.
                auto a = c.arg(0), b = c.arg(1);
                Foam retained = nullptr;
                int  result = 2;
                bool invert = false;
                switch (c.kind) {
                case Operation::BitAndNot:
                        if (value(b, 0))
                                retained = a;
                        else if (value(a, -1)) {
                                retained = b;
                                invert = true;
                        }
                        else if (value(a, 0) || value(b, -1) ||
                                 equalValue(a, b))
                                result = 0;
                        break;
                case Operation::BitOrNot:
                        if (value(b, -1))
                                retained = a;
                        else if (value(a, 0)) {
                                retained = b;
                                invert = true;
                        }
                        else if (value(a, -1) || value(b, 0) ||
                                 equalValue(a, b))
                                result = -1;
                        break;
                case Operation::Nand:
                case Operation::Nor:
                case Operation::Xnor:
                        for (unsigned side : {0u, 1u}) {
                                auto l = c.arg(side), r = c.arg(1 - side);
                                if (c.kind == Operation::Nand) {
                                        if (value(l, -1)) {
                                                retained = r;
                                                invert = true;
                                        }
                                        else if (value(l, 0))
                                                result = -1;
                                }
                                if (c.kind == Operation::Nor) {
                                        if (value(l, 0)) {
                                                retained = r;
                                                invert = true;
                                        }
                                        else if (value(l, -1))
                                                result = 0;
                                }
                                if (c.kind == Operation::Xnor) {
                                        if (value(l, 0)) {
                                                retained = r;
                                                invert = true;
                                        }
                                        else if (value(l, -1))
                                                retained = r;
                                }
                        }
                        if (!retained && result == 2 && equalValue(a, b)) {
                                if (c.kind == Operation::Xnor)
                                        result = -1;
                                else {
                                        retained = a;
                                        invert = true;
                                }
                        }
                        break;
                case Operation::Xor:
                        if (value(a, -1)) {
                                retained = b;
                                invert = true;
                        }
                        else if (value(b, -1)) {
                                retained = a;
                                invert = true;
                        }
                        break;
                default:
                        return f;
                }
                if (result != 2)
                        return constant(f, c, result, Family::Logical);
                if (!retained)
                        return f;
                if (!invert)
                        return identity(f, c, retained, Family::Logical);
                FoamOp op;
                foamOpEncode(1, foamOpWidth(c.info.selector), 0, 0, op);
                return replace(f, call(op, retained), Family::Logical,
                               retained);
        }
        Foam
        comparison(Foam f, const Call &c)
        {
                if (c.info.argumentCount() != 2 || !relation(c.kind))
                        return f;
                if (c.floating() &&
                    (!finite(c.arg(0), c) || !finite(c.arg(1), c)))
                        return f;
                if (!c.legacy() && foamOpFamily(c.info.selector) == 5 &&
                    (!validCharacter(c.arg(0)) || !validCharacter(c.arg(1))))
                        return f;
                if (equalValue(c.arg(0), c.arg(1)))
                        return constant(f, c,
                                        c.kind == Operation::EQ ||
                                                c.kind == Operation::LE ||
                                                c.kind == Operation::GE,
                                        c.floating() ? Family::Floating
                                                     : Family::Integer);
                if (!c.integer() && !c.floating())
                        return f;
                if (!c.legacy() && foamOpFamily(c.info.selector) == 3) {
                        for (unsigned side : {0u, 1u})
                                if (value(c.arg(side), 0)) {
                                        bool alwaysFalse =
                                                (c.kind == Operation::LT &&
                                                 side == 1) ||
                                                (c.kind == Operation::GT &&
                                                 side == 0);
                                        bool alwaysTrue =
                                                (c.kind == Operation::LE &&
                                                 side == 0) ||
                                                (c.kind == Operation::GE &&
                                                 side == 1);
                                        if (alwaysFalse || alwaysTrue)
                                                return constant(
                                                        f, c, alwaysTrue,
                                                        Family::Integer);
                                        FoamOp op;
                                        if (!related(c, Operation::IsZero, op))
                                                return f;
                                        Foam result = call(op, c.arg(1 - side));
                                        if (c.kind == Operation::NE ||
                                            c.kind == Operation::LT ||
                                            c.kind == Operation::GT)
                                                result = call(encodeBitsNot(),
                                                              result);
                                        return replace(f, result,
                                                       Family::Integer,
                                                       c.arg(1 - side));
                                }
                }
                for (unsigned side : {0u, 1u})
                        if (value(c.arg(side), 0)) {
                                Operation predicate =
                                        c.kind == Operation::EQ ||
                                                        c.kind == Operation::NE
                                                ? Operation::IsZero
                                        : (c.kind == Operation::LT &&
                                           side == 0) ||
                                                        (c.kind == Operation::
                                                                           GT &&
                                                         side == 1)
                                                ? Operation::IsPos
                                        : (c.kind == Operation::LT &&
                                           side == 1) ||
                                                        (c.kind == Operation::
                                                                           GT &&
                                                         side == 0)
                                                ? Operation::IsNeg
                                        : (c.kind == Operation::LE &&
                                           side == 0) ||
                                                        (c.kind == Operation::
                                                                           GE &&
                                                         side == 1)
                                                ? Operation::IsNeg
                                                : Operation::IsPos;
                                bool   negate = c.kind == Operation::NE ||
                                                c.kind == Operation::LE ||
                                                c.kind == Operation::GE;
                                FoamOp op;
                                if (!related(c, predicate, op))
                                        continue;
                                Foam next = call(op, c.arg(1 - side));
                                if (negate)
                                        next = c.legacy()
                                                       ? call(FOAM_BVal_BoolNot,
                                                              next)
                                                       : call(encodeBitsNot(),
                                                              next);
                                return replace(f, next, Family::Integer,
                                               c.arg(1 - side));
                        }
                return f;
        }
        static FoamOp
        encodeBitsNot()
        {
                FoamOp op{};
                foamOpEncode(1, 0, 0, 0, op);
                return op;
        }
        Foam
        positiveSignedLiteral(const Call &c, Foam f) const
        {
                if (c.legacy() || foamOpFamily(c.info.selector) != 2)
                        return nullptr;
                Constant literal;
                unsigned width = 1u << foamOpWidth(c.info.selector);
                if (readConstant(f, literal, target) != Refusal::None ||
                    literal.carrier != c.info.argument(0).type ||
                    foamc_compare(literal.bits, {0, 0}, width, FOAMC_SIGNED) >=
                            0)
                        return nullptr;
                // This is an exact literal proof, not a rewrite of a saturating or
                // checked intermediate. Its result must be representable and positive.
                FoamOp negate;
                if (!foamOpEncode(2, foamOpWidth(c.info.selector), 0, 4,
                                  negate))
                        return nullptr;
                Foam args[] = {f};
                auto result = evaluate(negate, args, target);
                if (result.refusal != Refusal::None)
                        return nullptr;
                Constant positive;
                if (readConstant(result.results[0], positive, target) ==
                            Refusal::None &&
                    foamc_compare(positive.bits, {0, 0}, width, FOAMC_SIGNED) >
                            0)
                        return result.results[0];
                foamFree(result.results[0]);
                return nullptr;
        }
        Foam
        integer(Foam f, const Call &c)
        {
                if (!c.integer() && !gcd(c))
                        return f;
                if (c.info.argumentCount() == 1) {
                        if (c.kind == Operation::Neg ||
                            c.kind == Operation::Next ||
                            c.kind == Operation::Prev) {
                                auto computed = literalEvaluation(
                                        f, c, Family::Integer);
                                if (computed != f)
                                        return computed;
                        }
                        Call inner(c.arg(0));
                        bool inverse = inner.valid &&
                                       ((c.kind == Operation::Neg &&
                                         inner.kind == Operation::Neg) ||
                                        (c.kind == Operation::Next &&
                                         inner.kind == Operation::Prev) ||
                                        (c.kind == Operation::Prev &&
                                         inner.kind == Operation::Next));
                        if (inverse && c.info.selector == inner.info.selector &&
                            c.kind != Operation::Neg)
                                inverse = false;
                        if (inverse &&
                            c.info.argument(0).type ==
                                    inner.info.argument(0).type &&
                            c.info.resultCount() == 1 &&
                            inner.info.resultCount() == 1) {
                                foamc_bits128 bound{};
                                bool          safe =
                                        c.legacy()
                                                ? c.info.argument(0).type ==
                                                          FOAM_BInt
                                                : c.mode() == 0 &&
                                                          inner.mode() == 0 &&
                                                          foamOpFamily(
                                                                  c.info.selector) ==
                                                                  foamOpFamily(
                                                                          inner.info
                                                                                  .selector);
                                if (c.legacy() &&
                                    c.info.argument(0).type == FOAM_SInt &&
                                    target.sintWidth &&
                                    nonnegativeBound(inner.arg(0), bound)) {
                                        auto max = foamc_shr(
                                                foamc_mask(target.sintWidth), 1,
                                                target.sintWidth);
                                        safe = foamc_compare(bound, max,
                                                             target.sintWidth,
                                                             FOAMC_UNSIGNED) <
                                               (c.kind == Operation::Prev ? 0
                                                                          : 1);
                                }
                                if (safe)
                                        return replace(f, inner.arg(0),
                                                       Family::Integer,
                                                       inner.arg(0));
                        }
                        return f;
                }
                if (c.info.argumentCount() != 2)
                        return f;
                auto a = c.arg(0), b = c.arg(1);
                if (c.kind == Operation::Add) {
                        if (value(a, 0))
                                return identity(f, c, b, Family::Integer);
                        if (value(b, 0))
                                return identity(f, c, a, Family::Integer);
                }
                if (c.kind == Operation::Sub) {
                        if (value(b, 0))
                                return identity(f, c, a, Family::Integer);
                        if (equalValue(a, b))
                                return constant(f, c, 0, Family::Integer);
                        if (value(a, 0) && !c.legacy() &&
                            foamOpFamily(c.info.selector) == 3 && c.mode() == 1)
                                return constant(f, c, 0, Family::Integer);
                        FoamOp neg;
                        if (value(a, 0) && related(c, Operation::Neg, neg))
                                return replace(f, call(neg, b), Family::Integer,
                                               b);
                }
                if (c.legacy() &&
                    (c.kind == Operation::Add || c.kind == Operation::Sub)) {
                        Foam      other = nullptr;
                        Operation kind = Operation::Unknown;
                        if (value(b, 1)) {
                                other = a;
                                kind = c.kind == Operation::Add
                                               ? Operation::Next
                                               : Operation::Prev;
                        }
                        else if (c.kind == Operation::Add && value(a, 1)) {
                                other = b;
                                kind = Operation::Next;
                        }
                        FoamOp op;
                        if (other && related(c, kind, op))
                                return replace(f, call(op, other),
                                               Family::Integer, other);
                }
                if (c.kind == Operation::Mul) {
                        if (value(a, 1))
                                return identity(f, c, b, Family::Integer);
                        if (value(b, 1))
                                return identity(f, c, a, Family::Integer);
                        if (value(a, 0) || value(b, 0))
                                return constant(f, c, 0, Family::Integer);
                }
                if ((c.kind == Operation::Quo || c.kind == Operation::Div) &&
                    value(a, 0)) {
                        auto computed =
                                literalEvaluation(f, c, Family::Integer);
                        if (computed != f)
                                return computed;
                }
                if ((c.kind == Operation::Quo || c.kind == Operation::Div) &&
                    value(b, 1))
                        return identity(f, c, a, Family::Integer);
                if ((c.kind == Operation::Rem || c.kind == Operation::Mod) &&
                    value(b, 1))
                        return constant(f, c, 0, Family::Integer);
                if (gcd(c) && (value(a, 1) || value(b, 1)))
                        return constant(f, c, 1, Family::Integer);
                // One-way normal forms. Signed legacy range is not assumed; modular
                // algebra is never used for saturating or checked intermediate results.
                bool modular = !c.legacy() && c.mode() == 0;
                if ((c.kind == Operation::Add || c.kind == Operation::Sub) &&
                    (c.legacy() ||
                     (!c.legacy() && foamOpFamily(c.info.selector) == 2 &&
                      c.mode() <= 2) ||
                     modular)) {
                        for (unsigned side : {1u, 0u}) {
                                if (side == 0 && c.kind == Operation::Sub)
                                        continue;
                                auto negative = c.arg(side),
                                     other = c.arg(1 - side);
                                Call neg(negative);
                                Foam positive = nullptr;
                                bool fresh = false;
                                bool big = c.legacy() &&
                                           c.info.argument(0).type == FOAM_BInt;
                                FoamOp matchingNeg{};
                                if (neg.valid && neg.kind == Operation::Neg &&
                                    neg.info.resultCount() == 1 &&
                                    related(c, Operation::Neg, matchingNeg) &&
                                    neg.info.selector == matchingNeg &&
                                    (big || (modular && neg.mode() == 0)))
                                        positive = neg.arg(0);
                                else if ((foamTag(negative) == FOAM_SInt &&
                                          negative->foamSInt.SIntData < 0) ||
                                         (foamTag(negative) == FOAM_BInt &&
                                          bintIsNeg(negative->foamBInt
                                                            .BIntData))) {
                                        FoamOp op;
                                        if (related(c, Operation::Neg, op)) {
                                                Foam args[] = {negative};
                                                auto result = evaluate(op, args,
                                                                       target);
                                                if (result.refusal ==
                                                    Refusal::None) {
                                                        positive =
                                                                result.results
                                                                        [0];
                                                        fresh = true;
                                                }
                                        }
                                }
                                if (!positive && !c.legacy() &&
                                    foamIsFixedBitType(foamTag(negative))) {
                                        positive = positiveSignedLiteral(
                                                c, negative);
                                        fresh = positive != nullptr;
                                }
                                if (!positive)
                                        continue;
                                FoamOp op;
                                bool   safe = side == 1 || fresh ||
                                              (total(other) && total(positive));
                                if (safe && related(c,
                                                    c.kind == Operation::Add
                                                            ? Operation::Sub
                                                            : Operation::Add,
                                                    op))
                                        return replace(
                                                f, call(op, other, positive),
                                                Family::Integer, other,
                                                fresh ? nullptr : positive);
                                if (fresh)
                                        foamFree(positive);
                        }
                }
                return strength(f, c);
        }
        Foam
        strength(Foam f, const Call &c)
        {
                if (c.kind != Operation::Mul || c.info.resultCount() != 1 ||
                    c.mode() != 0)
                        return f;
                for (unsigned side : {0u, 1u}) {
                        auto     literal = c.arg(side), other = c.arg(1 - side);
                        unsigned shift = 0;
                        bool     power = false;
                        if (foamTag(literal) == FOAM_BInt) {
                                auto n = literal->foamBInt.BIntData;
                                if (!bintIsNeg(n) && bintGT(n, bint1)) {
                                        shift = bintLength(n) - 1;
                                        auto test = bintShift(bint1, shift);
                                        power = bintEQ(n, test);
                                        bintFree(test);
                                }
                        }
                        else {
                                Constant n;
                                if (readConstant(literal, n, target) ==
                                            Refusal::None &&
                                    (n.bits.lo || n.bits.hi)) {
                                        unsigned w =
                                                c.legacy()
                                                        ? target.sintWidth
                                                        : 1u << foamOpWidth(
                                                                  c.info.selector);
                                        if (w &&
                                            foamc_popcount(n.bits, w) == 1) {
                                                shift = foamc_ctz(n.bits, w);
                                                power = shift > 0;
                                        }
                                }
                        }
                        if (!power)
                                continue;
                        if (c.legacy()) {
                                if (c.info.argument(0).type == FOAM_BInt) {
                                        Foam     count = foamNewSInt(shift);
                                        Constant represented;
                                        if (readConstant(count, represented,
                                                         target) !=
                                            Refusal::None) {
                                                foamFree(count);
                                                continue;
                                        }
                                        return replace(
                                                f,
                                                call(FOAM_BVal_BIntShiftUp,
                                                     other, count),
                                                Family::Integer, other);
                                }
                                foamc_bits128 bound{};
                                if (!target.sintWidth || shift > 30 ||
                                    !nonnegativeBound(other, bound))
                                        continue;
                                auto max =
                                        foamc_shr(foamc_mask(target.sintWidth),
                                                  1, target.sintWidth);
                                if (foamc_compare(bound,
                                                  foamc_shr(max, shift,
                                                            target.sintWidth),
                                                  target.sintWidth,
                                                  FOAMC_UNSIGNED) > 0)
                                        continue;
                                return replace(f,
                                               call(FOAM_BVal_SIntShiftUp,
                                                    other, foamNewSInt(shift)),
                                               Family::Integer, other);
                        }
                        FoamOp op;
                        foamOpEncode(1, foamOpWidth(c.info.selector), 0, 9, op);
                        return replace(
                                f,
                                call(op, other,
                                     materialize({FOAM_Bits64, {shift, 0}})),
                                Family::Integer, other);
                }
                return f;
        }
        Foam
        literalEvaluation(Foam f, const Call &c, Family family)
        {
                if (family == Family::Floating && !foldFloats)
                        return f;
                for (unsigned i = 0; i < c.info.argumentCount(); ++i)
                        if (!foamIsScalarLiteralTag(foamTag(c.arg(i))) &&
                            foamTag(c.arg(i)) != FOAM_BInt)
                                return f;
                auto result = evaluate(
                        c.info.selector,
                        {f->foamBCall.argv, c.info.argumentCount()}, target);
                if (result.refusal != Refusal::None ||
                    result.count != c.info.resultCount())
                        return f;
                for (Foam v : result.values())
                        if (!hasPortableLiteralEncoding(v)) {
                                for (Foam owned : result.values())
                                        foamFree(owned);
                                return f;
                        }
                Foam v = result.results[0];
                if (result.count > 1) {
                        v = foamNewEmpty(FOAM_Values, result.count);
                        for (unsigned i = 0; i < result.count; ++i)
                                foamArgv(v)[i].code = result.results[i];
                }
                return replace(f, v, family);
        }
        Foam
        floating(Foam f, const Call &c)
        {
                if (!c.floating() || c.info.resultCount() != 1 || c.mode() != 0)
                        return f;
                if (c.info.argumentCount() == 1 && c.kind == Operation::Neg) {
                        auto computed =
                                literalEvaluation(f, c, Family::Floating);
                        if (computed != f)
                                return computed;
                        Call inner(c.arg(0));
                        if (inner.valid &&
                            inner.info.selector == c.info.selector &&
                            finite(inner.arg(0), c))
                                return replace(f, inner.arg(0),
                                               Family::Floating, inner.arg(0));
                }
                if (c.info.argumentCount() != 2)
                        return f;
                auto a = c.arg(0), b = c.arg(1);
                // Literal assistance for the historical identity family reuses the
                // semantic evaluator, not host FP arithmetic or a second folder.
                if (c.kind == Operation::Add || c.kind == Operation::Sub ||
                    c.kind == Operation::Mul || c.kind == Operation::Div) {
                        bool identityLiteral = floatOne(a, c) ||
                                               floatOne(b, c) || value(a, 0) ||
                                               value(b, 0) || foamEqual(a, b);
                        if (identityLiteral) {
                                auto computed = literalEvaluation(
                                        f, c, Family::Floating);
                                if (computed != f)
                                        return computed;
                        }
                }
                if (c.kind == Operation::Add || c.kind == Operation::Sub) {
                        for (unsigned side : {1u, 0u}) {
                                if (side == 0 && c.kind == Operation::Sub)
                                        continue;
                                Call   neg(c.arg(side));
                                auto   other = c.arg(1 - side);
                                FoamOp matchingNeg{};
                                if (!neg.valid || neg.kind != Operation::Neg ||
                                    !related(c, Operation::Neg, matchingNeg) ||
                                    neg.info.selector != matchingNeg ||
                                    !finite(neg.arg(0), c) || !finite(other, c))
                                        continue;
                                if (side == 0 &&
                                    (!total(neg.arg(0)) || !total(other)))
                                        continue;
                                FoamOp op;
                                if (related(c,
                                            c.kind == Operation::Add
                                                    ? Operation::Sub
                                                    : Operation::Add,
                                            op))
                                        return replace(
                                                f, call(op, other, neg.arg(0)),
                                                Family::Floating, other,
                                                neg.arg(0));
                        }
                }
                if (c.kind == Operation::Mul) {
                        if (floatOne(b, c) && finite(a, c))
                                return identity(f, c, a, Family::Floating);
                        if (floatOne(a, c) && finite(b, c))
                                return identity(f, c, b, Family::Floating);
                }
                if (c.kind == Operation::Div && floatOne(b, c) && finite(a, c))
                        return identity(f, c, a, Family::Floating);

                return f;
        }
        Foam
        conversion(Foam f)
        {
                auto a = f->foamCast.expr;
                auto destination = FoamTag(f->foamCast.type);
                if (foamExprType(a, prog, formats, nullptr, nullptr, nullptr) ==
                    destination)
                        return replace(f, a, Family::Conversion, a);
                if (foamTag(a) == FOAM_Cast) {
                        auto original = a->foamCast.expr;
                        auto source = foamExprType(original, prog, formats,
                                                   nullptr, nullptr, nullptr);
                        unsigned sw = foamFixedBitWidth(source),
                                 middle = foamFixedBitWidth(
                                         FoamTag(a->foamCast.type));
                        if (source == destination && sw && middle >= sw)
                                return replace(f, original, Family::Conversion,
                                               original);
                }
                return f;
        }
        Foam
        specialCall(Foam f, const Call &c)
        {
                if (c.info.selector != FOAM_BVal_BIntToSInt &&
                    c.info.selector != FOAM_BVal_SIntToBInt)
                        return f;
                auto     a = c.arg(0);
                Foam     next = nullptr;
                Constant literal;
                if (c.info.selector == FOAM_BVal_SIntToBInt &&
                    foamTag(a) == FOAM_SInt &&
                    readConstant(a, literal, target) == Refusal::None)
                        next = foamNewBInt(bintNew(a->foamSInt.SIntData));
                if (c.info.selector == FOAM_BVal_BIntToSInt &&
                    foamTag(a) == FOAM_BInt && target.sintWidth) {
                        // Retain the historical portable small range, additionally proving
                        // selected-target representability before extracting an immediate.
                        auto n = a->foamBInt.BIntData;
                        if (bintIsSmall(n) && bintGT(n, bintNew(-(1L << 24))) &&
                            bintLT(n, bintNew(1L << 24))) {
                                Foam     candidate = foamNewSInt(bintSmall(n));
                                Constant value;
                                if (readConstant(candidate, value, target) ==
                                    Refusal::None)
                                        next = candidate;
                                else
                                        foamFree(candidate);
                        }
                }
                return replace(f, next, Family::Conversion);
        }
        /* Construction/extraction normal forms for every registered Bits width.
     * With W=2H, lowH(concat(h,l))=l and
     * lowH(shr(concat(h,l),H))=h; conversely concatenating those two
     * constituents of x recovers x. These are bit identities, independent of
     * the target's register width. Only discard total unused expressions and
     * collapse duplicate evaluation when the existing total/equality proofs
     * permit it. In particular an effectful high operand cannot disappear
     * merely because only the low result is wanted.
     *
     * Run in the established postorder peephole traversal. Construction of
     * the high-word extraction below can first become a zero extension, so
     * truncation-of-extension is also a normal form. All rewrites shrink the
     * tree or move one way from concatenation to scalar conversion. Native
     * lowering can then keep constituents in registers; there is no new ABI
     * or special-purpose aggregate representation here.
     */
        Foam
        packing(Foam f, const Call &c)
        {
                if (c.legacy())
                        return f;
                auto family = foamOpFamily(c.info.selector),
                     width = foamOpWidth(c.info.selector);
                auto operation = foamOpOperation(c.info.selector);
                auto concat = [&](const Call &x, unsigned w) {
                        return x.valid && !x.legacy() &&
                               foamOpFamily(x.info.selector) == 1 &&
                               foamOpWidth(x.info.selector) == w &&
                               foamOpOperation(x.info.selector) == 36;
                };
                auto trunc = [&](const Call &x, unsigned source,
                                 unsigned destination) {
                        return x.valid && !x.legacy() &&
                               foamOpFamily(x.info.selector) == 8 &&
                               foamOpWidth(x.info.selector) == destination &&
                               foamOpOperation(x.info.selector) == 18 + source;
                };
                auto highShift = [&](const Call &x, unsigned w) {
                        if (!x.valid || x.legacy() ||
                            foamOpFamily(x.info.selector) != 1 ||
                            foamOpWidth(x.info.selector) != w ||
                            foamOpOperation(x.info.selector) != 10)
                                return false;
                        Constant count;
                        return readConstant(x.arg(1), count, target) ==
                                       Refusal::None &&
                               count.bits.hi == 0 &&
                               count.bits.lo == (1u << (w - 1));
                };
                if (family == 8 && operation >= 18 && operation <= 25) {
                        unsigned source = operation - 18;
                        Call     input(c.arg(0));
                        if (source == width + 1 && concat(input, source) &&
                            total(input.arg(0)))
                                return replace(f, input.arg(1),
                                               Family::Conversion,
                                               input.arg(1));
                        // Truncating an extension back to its input width preserves every
                        // original bit, for both sign and zero extension.
                        if (input.valid && !input.legacy() &&
                            foamOpFamily(input.info.selector) == 8 &&
                            foamOpWidth(input.info.selector) == source &&
                            (foamOpOperation(input.info.selector) ==
                                     2 + width ||
                             foamOpOperation(input.info.selector) ==
                                     10 + width))
                                return replace(f, input.arg(0),
                                               Family::Conversion,
                                               input.arg(0));
                }
                if (family != 1 || width == 0)
                        return f;
                if (operation == 10 && highShift(c, width)) {
                        Call input(c.arg(0));
                        if (concat(input, width) && total(input.arg(1))) {
                                FoamOp     extension;
                                FoamOpInfo info{};
                                if (foamOpEncode(8, width, 0, 10 + width - 1,
                                                 extension) &&
                                    foamOpInfo(extension, info))
                                        return replace(
                                                f,
                                                call(extension, input.arg(0)),
                                                Family::Conversion,
                                                input.arg(0));
                        }
                }
                if (operation == 36) {
                        Call high(c.arg(0)), low(c.arg(1));
                        if (trunc(high, width, width - 1) &&
                            trunc(low, width, width - 1)) {
                                Call shifted(high.arg(0));
                                if (highShift(shifted, width) &&
                                    equalValue(shifted.arg(0), low.arg(0)))
                                        return replace(f, low.arg(0),
                                                       Family::Conversion,
                                                       low.arg(0));
                        }
                }
                return f;
        }
        Foam
        simplify(Foam f)
        {
                if (foamTag(f) == FOAM_BCall) {
                        Call c(f);
                        if (!c.valid)
                                return f;
                        if (Foam packed = packing(f, c); packed != f)
                                return packed;
                        if (c.info.selector == FOAM_BVal_BIntToSInt ||
                            c.info.selector == FOAM_BVal_SIntToBInt)
                                return specialCall(f, c);
                        if (relation(c.kind))
                                return comparison(f, c);
                        switch (c.kind) {
                        case Operation::Not:
                        case Operation::And:
                        case Operation::Or:
                        case Operation::Xor:
                        case Operation::BitAndNot:
                        case Operation::BitOrNot:
                        case Operation::Nand:
                        case Operation::Nor:
                        case Operation::Xnor:
                                return logical(f, c);
                        case Operation::Zero:
                        case Operation::One:
                                if (c.info.resultCount() == 1 &&
                                    c.info.result(0).type == FOAM_Bool)
                                        return logical(f, c);
                                break;
                        default:
                                break;
                        }
                        if (c.integer() || gcd(c))
                                return integer(f, c);
                        if (c.floating())
                                return floating(f, c);
                }
                else if (foamTag(f) == FOAM_Cast)
                        return conversion(f);
                else if (foamTag(f) == FOAM_If) {
                        bool b;
                        if (conditionValue(f->foamIf.test, b))
                                return replace(f,
                                               b ? foamNewGoto(f->foamIf.label)
                                                 : foamNewNOp(),
                                               Family::Control);
                }
                else if (foamTag(f) == FOAM_Select) {
                        unsigned index;
                        if (selectIndex(f->foamSelect.op, foamArgc(f) - 1,
                                        index, target))
                                return replace(
                                        f,
                                        foamNewGoto(f->foamSelect.argv[index]),
                                        Family::Control);
                }
                else if (foamTag(f) == FOAM_EEnsure &&
                         foamTag(f->foamEEnsure.env) == FOAM_Env)
                        return replace(f, foamNewNOp(), Family::Structure);
                else if (foamTag(f) == FOAM_NonAssoc) {
                        auto a = f->foamNonAssoc.expr;
                        auto literal = a;
                        while (foamTag(literal) == FOAM_Cast)
                                literal = literal->foamCast.expr;
                        if (foamTag(a) == FOAM_NonAssoc ||
                            foamIsScalarLiteralTag(foamTag(literal)) ||
                            foamTag(literal) == FOAM_BInt ||
                            foamTag(literal) == FOAM_Nil)
                                return replace(f, a, Family::Structure, a);
                }
                return f;
        }
        Foam
        visit(Foam f)
        {
                ++stats.visited;
                foamIter(f, arg, *arg = visit(*arg));
                // Children are already processed. Reconsider only a changed root;
                // every action shrinks the tree or moves to a one-way normal form.
                unsigned steps = 0;
                for (; steps < 8; ++steps) {
                        auto next = simplify(f);
                        if (next == f)
                                break;
                        f = next;
                }
                stats.maxRootRewrites =
                        std::max(stats.maxRootRewrites, std::size_t(steps));
                return f;
        }

      public:
        Peephole(Foam p, Foam fmt, Target t, PeepNewStats &s, bool fp)
            : prog(p), formats(fmt), target(t), stats(s), foldFloats(fp)
        {
        }
        Foam
        run()
        {
                if (!foamOptInfo(prog))
                        foamOptInfo(prog) =
                                inlInfoNew(nullptr, prog, nullptr, false);
                if (!optIsPeepPending(prog))
                        return prog;
                optResetPeepPending(prog);
                prog->foamProg.body = visit(prog->foamProg.body);
                if (changed) {
                        optSetJFlowPending(prog);
                        optSetCPropPending(prog);
                }
                return prog;
        }
};
} // namespace
Foam
peepNewProg(Foam p, bool floats, Target target, PeepNewStats *stats,
            Foam formats)
{
        PeepNewStats runStats{};
        return Peephole(p, formats, target, stats ? *stats : runStats, floats)
                .run();
}
Foam
peepNewUnit(Foam u, bool floats, Target target, PeepNewStats *stats)
{
        PeepNewStats runStats{};
        if (stats)
                *stats = {};
        foamIter(u->foamUnit.defs, arg, {
                auto p = (*arg)->foamDef.rhs;
                if (foamTag(p) == FOAM_Prog)
                        peepNewProg(p, floats, target,
                                    stats ? stats : &runStats,
                                    u->foamUnit.formats);
        });
        assert(foamAudit(u));
        return u;
}
