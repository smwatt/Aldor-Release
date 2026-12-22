/*****************************************************************************
 *
 * of_cfoldnew.cpp: B41.2 — New Constant Folder. Explicit semantic
 * evaluation, no rule engine.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// B41.2 — New Constant Folder. Explicit semantic evaluation, no rule engine.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axlphase.h"
#include "of_cfoldnew.h"
#include "of_util.h"
#include "optfoam.h"
#include "inlutil.h"
#include "of_inlin.h"
#include "cmdline.h"

namespace {
using namespace aldor::scalar;
bool
scalarCarrier(int type)
{
        return type == FOAM_Bool || type == FOAM_Word || type == FOAM_Byte ||
               type == FOAM_Char || type == FOAM_HInt || type == FOAM_SInt ||
               type == FOAM_BInt || type == FOAM_SFlo || type == FOAM_DFlo ||
               (type >= FOAM_Bits1 && type <= FOAM_Bits128);
}
class Folder {
        Foam           unit, formats, program = nullptr;
        bool           all, floats;
        Target         target;
        CfoldNewStats &stats;
        bool           changed = false;
        Foam
        replace(Foam old, Foam value)
        {
                foamPos(value) = foamPos(old);
                foamSyme(value) = foamSyme(old);
                value->hdr.defnId = old->hdr.defnId;
                foamFree(old);
                changed = true;
                ++stats.folded;
                return value;
        }
        Foam
        lowerRawSize(Foam f)
        {
                if (!all || foamArgc(f) != 2 ||
                    foamTag(f->foamBCall.argv[0]) != FOAM_BCall)
                        return f;
                auto        arg = f->foamBCall.argv[0];
                FoamBValTag size;
                if (foamArgc(arg) != 1)
                        return f;
                switch (arg->foamBCall.op) {
#define SIZE(T)                                                                \
        case FOAM_BVal_Type##T:                                                \
                size = FOAM_BVal_SizeOf##T;                                    \
                break
                        SIZE(Nil);
                        SIZE(Char);
                        SIZE(Bool);
                        SIZE(Byte);
                        SIZE(HInt);
                        SIZE(SInt);
                        SIZE(BInt);
                        SIZE(SFlo);
                        SIZE(DFlo);
                        SIZE(Word);
                        SIZE(Clos);
                        SIZE(Ptr);
                        SIZE(Rec);
                        SIZE(Arr);
                        SIZE(TR);
#undef SIZE
                default:
                        return f;
                }
                return replace(f, foamNew(FOAM_BCall, 1, size));
        }
        Foam
        call(Foam f)
        {
                unsigned   selector = unsigned(f->foamBCall.op);
                FoamOpInfo info{};
                if (!foamOpInfo(selector, info))
                        return f;
                if (selector == FOAM_BVal_RawRepSize)
                        return lowerRawSize(f);
                if (usesFloatingPoint(selector) ? (!floats || cmdFloatRepFlag)
                                                : !all)
                        return f;
                ++stats.attempted;
                auto result = evaluate(
                        selector,
                        {f->foamBCall.argv, std::size_t(foamArgc(f) - 1)},
                        target);
                if (result.refusal != Refusal::None) {
                        ++stats.refused[unsigned(result.refusal)];
                        return f;
                }
                if (result.count != info.resultCount() || !result.count) {
                        for (Foam value : result.values())
                                foamFree(value);
                        ++stats.refused[unsigned(Refusal::TypeMismatch)];
                        return f;
                }
                for (Foam literal : result.values()) {
                        if (!hasPortableLiteralEncoding(literal)) {
                                for (Foam owned : result.values())
                                        foamFree(owned);
                                ++stats.refused[unsigned(
                                        Refusal::ResultEncoding)];
                                return f;
                        }
                }
                Foam value = result.results[0];
                if (result.count > 1) {
                        value = foamNewEmpty(FOAM_Values, result.count);
                        for (unsigned i = 0; i < result.count; ++i)
                                foamArgv(value)[i].code = result.results[i];
                }
                return replace(f, value);
        }
        Foam
        cast(Foam f)
        {
                if (!all)
                        return f;
                auto type = FoamTag(f->foamCast.type);
                Foam arg = f->foamCast.expr;
                if (!scalarCarrier(type))
                        return f;
                // Identity preserves evaluation exactly once. No broad cancellation of
                // round trips through narrowing integers, Word, pointers or aggregates.
                if (foamExprType(arg, program, formats, nullptr, nullptr,
                                 nullptr) == type) {
                        foamFreeNode(f);
                        changed = true;
                        ++stats.castsRemoved;
                        return arg;
                }
                auto converted = convert(type, arg, target);
                if (converted.refusal == Refusal::None)
                        return replace(f, converted.results[0]);
                return f;
        }
        Foam
        expression(Foam f)
        {
                ++stats.visited;
                if (foamTag(f) == FOAM_Seq) {
                        for (int i = 0; i < foamArgc(f); ++i) {
                                Foam statement = expression(f->foamSeq.argv[i]);
                                f->foamSeq.argv[i] = statement;
                                if (i)
                                        copiedText(f->foamSeq.argv[i - 1],
                                                   statement);
                        }
                        return f;
                }
                foamIter(f, arg, *arg = expression(*arg));
                if (foamTag(f) == FOAM_BCall)
                        return call(f);
                if (foamTag(f) == FOAM_Cast)
                        return cast(f);
                return f;
        }
        void
        copiedText(Foam previous, Foam statement)
        {
                /* Source inlining can put a literal string in a Word local
                 * immediately before its text conversion. Observe only this
                 * adjacent definition: do not propagate an array identity or
                 * follow a reference across writes, calls or control flow. */
                if (foamTag(previous) != FOAM_Set ||
                    foamTag(statement) != FOAM_Set ||
                    foamTag(previous->foamSet.lhs) != FOAM_Loc)
                        return;
                /* The interpreter evaluates the store address first. An
                 * opaque call there can invalidate the adjacent literal fact. */
                if (foamHasSideEffect(statement->foamSet.lhs))
                        return;
                Foam value = previous->foamSet.rhs;
                Foam invocation = statement->foamSet.rhs;
                if (foamTag(value) != FOAM_Cast ||
                    value->foamCast.type != FOAM_Word ||
                    foamTag(value->foamCast.expr) != FOAM_Arr ||
                    value->foamCast.expr->foamArr.baseType != FOAM_Char ||
                    foamTag(invocation) != FOAM_BCall ||
                    foamBCallArgc(invocation) != 1 ||
                    operation(invocation->foamBCall.op) !=
                        Operation::TextConversion)
                        return;
                Foam argument = invocation->foamBCall.argv[0];
                if (foamTag(argument) != FOAM_Cast ||
                    argument->foamCast.type != FOAM_Arr ||
                    foamTag(argument->foamCast.expr) != FOAM_Loc ||
                    argument->foamCast.expr->foamLoc.index !=
                        previous->foamSet.lhs->foamLoc.index)
                        return;

                Foam probe = foamCopy(invocation);
                foamFree(probe->foamBCall.argv[0]);
                probe->foamBCall.argv[0] =
                    foamNewCast(FOAM_Arr, foamCopy(value));
                Foam folded = call(probe);
                if (folded == probe) {
                        foamFree(probe);
                        return;
                }
                foamFree(invocation);
                statement->foamSet.rhs = folded;
        }
        void
        promote()
        {
                Foam    defs = unit->foamUnit.defs;
                FoamBox declarations = fboxNew(foamUnitConstants(unit)),
                        definitions = fboxNew(defs);
                for (int i = 0; i < foamArgc(defs); ++i) {
                        Foam prog = defs->foamDDef.argv[i]->foamDef.rhs;
                        if (foamTag(prog) != FOAM_Prog)
                                continue;
                        auto body = prog->foamProg.body;
                        for (int j = 0; j < foamArgc(body); ++j) {
                                auto def = body->foamSeq.argv[j];
                                if (foamTag(def) != FOAM_Def ||
                                    !foamIsData(def->foamDef.rhs))
                                        continue;
                                auto lhs = def->foamDef.lhs;
                                Syme syme = foamSyme(lhs);
                                if (!syme || !genIsLocalConst(syme) ||
                                    genHasConstNum(syme))
                                        continue;
                                auto rhs = def->foamDef.rhs;
                                auto decl = foamNewDecl(
                                        foamExprType(rhs, prog, formats,
                                                     nullptr, nullptr, nullptr),
                                        strCopy(symeString(syme)),
                                        emptyFormatSlot);
                                auto index = fboxAdd(declarations, decl);
                                auto copy = foamNewDef(foamNewConst(index),
                                                       foamCopy(rhs));
                                foamSyme(copy->foamDef.lhs) = syme;
                                genSetConstNum(syme, def->hdr.defnId, index,
                                               false);
                                fboxAdd(definitions, copy);
                                ++stats.promoted;
                        }
                }
                foamUnitConstants(unit) = fboxMake(declarations);
                unit->foamUnit.defs = fboxMake(definitions);
        }

      public:
        Folder(Foam u, bool a, bool fp, Target t, CfoldNewStats &s)
            : unit(u), formats(u->foamUnit.formats), all(a), floats(fp),
              target(t), stats(s)
        {
        }
        bool
        run()
        {
                auto defs = unit->foamUnit.defs;
                for (int i = 0; i < foamArgc(defs); ++i) {
                        program = defs->foamDDef.argv[i]->foamDef.rhs;
                        if (foamTag(program) != FOAM_Prog)
                                continue;
                        if (!foamOptInfo(program))
                                foamOptInfo(program) = inlInfoNew(
                                        nullptr, program, nullptr, false);
                        changed = false;
                        program->foamProg.body =
                                expression(program->foamProg.body);
                        if (changed) {
                                optSetPeepPending(program);
                                optSetCPropPending(program);
                        }
                }
                promote();
                assert(foamAudit(unit));
                return stats.promoted != 0;
        }
};
}
bool
cfoldNewUnit(Foam unit, bool all, bool floats, aldor::scalar::Target target,
             CfoldNewStats *stats)
{
        assert(foamTag(unit)==FOAM_Unit);
        CfoldNewStats runStats{};
        if (stats)
                *stats = {};
        return Folder(unit, all, floats, target, stats ? *stats : runStats)
                .run();
}
