/*****************************************************************************
 *
 * of_coalesce.cpp: Carry-connected arithmetic width canonicalization.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
/*
 * Carry-connected arithmetic width canonicalization.
 *
 *   (l0,c1) := BitsN_AddCarry(c0,a0,b0)
 *   (l1,c2) := BitsN_AddCarry(c1,a1,b1)
 *
 * becomes one operation on A = concat(a1,a0), B = concat(b1,b0):
 *
 *   (w,c2) := Bits2N_AddCarry(c0,A,B)
 *   l0 := lowN(w); l1 := lowN(w >> N)
 *
 * SubBorrow has the identical decomposition. With radix Q=2^N, substituting
 * a0+b0+c0=l0+Q*c1 into the high-digit equation proves
 * A+B+c0=l0+Q*l1+Q^2*c2; subtraction follows with negative borrow terms.
 * The high constituent is the first argument of Concat. No intermediate carry
 * is discarded if another use can observe it: authoritative reaching-definition
 * chains must establish a unique, single-use path, optionally through direct
 * local copies, from the first carry to the second input.
 *
 * This initial pass handles straight-line basic blocks and pure scalar operands.
 * Inputs of the later operation must already be available before the first;
 * neither its outputs nor their previous values may be observed in between.
 * Intervening statements must be total local scalar assignments. In particular,
 * loads and stores form a boundary: moving a future load before an aliased store
 * would change the program. There is no implicit disjointness assumption for
 * mathematical arrays. The independently proved native memory scheduler can
 * expose additional legal chains in its reordered branch (of_schedule.cpp).
 *
 * Legality is independent of profitability. Only assigned wider selectors up to
 * the existing maximum width are used. Packing/extraction uses existing scalar
 * operations; backends remain free to decompose the wider mathematical operation.
 * Repeated rounds discover pairs, including wider pairs when their existing
 * use/dependency proofs permit it. Total packing expressions retain their
 * authoritative metadata; assigned selectors bound widening at Bits128. There
 * is no primitive-family expansion or target-specific arithmetic assumption.
 *
 * Run after inlining/representation simplification and optional loop expansion,
 * then run ordinary copy/dead-assignment cleanup. Recompute use-def information
 * after each rewrite: old chains are not valid after introducing definitions.
 */
#include "of_coalesce.h"
#include "of_chain.h"
#include "flog.h"
#include "usedef.h"
#include "of_util.h"
#include "foamscalarsem.h"
#include <map>
#include <set>

namespace {
using Trees = StoRootVector<Foam>;
using NodeLess = FoamChainNodeLess;
using Nodes = std::set<Foam, NodeLess, StoRootAllocator<Foam>>;
struct Carry {
        Foam statement{}, call{}, low{}, carry{};
};

Foam
call(Foam statement)
{
        if (foamTag(statement) != FOAM_Set)
                return nullptr;
        Foam rhs = statement->foamSet.rhs;
        return foamTag(rhs) == FOAM_MFmt ? rhs->foamMFmt.value : rhs;
}
bool
carry(Foam statement, Carry &out)
{
        Foam f = call(statement);
        if (!f || foamTag(f) != FOAM_BCall ||
            foamOpFamily(f->foamBCall.op) != 1 ||
            foamOpMode(f->foamBCall.op) != 0 ||
            (foamOpOperation(f->foamBCall.op) != 37 &&
             foamOpOperation(f->foamBCall.op) != 38))
                return false;
        Foam lhs = statement->foamSet.lhs;
        if (foamTag(lhs) != FOAM_Values || foamArgc(lhs) != 2 ||
            foamTag(lhs->foamValues.argv[0]) != FOAM_Loc ||
            foamTag(lhs->foamValues.argv[1]) != FOAM_Loc)
                return false;
        out = {statement, f, lhs->foamValues.argv[0], lhs->foamValues.argv[1]};
        return out.low->foamLoc.index != out.carry->foamLoc.index;
}

bool
pureScalar(Foam value, Foam program, Foam formats,
           const aldor::scalar::Target &target)
{
        switch (foamTag(value)) {
        case FOAM_Loc:
        case FOAM_Par:
                return true;
        case FOAM_Cast:
                return ofIsBitPreservingCast(value, program, formats, target) &&
                       pureScalar(value->foamCast.expr, program, formats,
                                  target);
        case FOAM_NonAssoc:
                return pureScalar(value->foamNonAssoc.expr, program, formats,
                                  target);
        case FOAM_BCall: {
                FoamOpInfo info{};
                if (!foamOpInfo(value->foamBCall.op, info) ||
                    info.hasSideEffects() ||
                    info.exceptions() != FoamOpException::CannotRaise ||
                    info.resultCount() != 1)
                        return false;
                foamIter(value, a, {
                        if (!pureScalar(*a, program, formats, target))
                                return false;
                });
                return true;
        }
        default:
                return foamIsScalarLiteralTag(foamTag(value));
        }
}

void
writes(Foam lhs, std::set<AInt> &out)
{
        if (foamTag(lhs) == FOAM_Loc)
                out.insert(lhs->foamLoc.index);
        else if (foamTag(lhs) == FOAM_Values)
                foamIter(lhs, a, writes(*a, out));
}
bool
mentions(Foam f, const std::set<AInt> &variables)
{
        if (foamTag(f) == FOAM_Loc && variables.count(f->foamLoc.index))
                return true;
        foamIter(f, a, {
                if (mentions(*a, variables))
                        return true;
        });
        return false;
}

// Shared authoritative single-use/origin proof, also used by hint publication.
bool
origin(Foam input, const FoamChainUseDef &proof, Carry &first, Trees &copies)
{
        FoamChainOperation op;
        return proof.origin(input, op, copies) && carry(op.statement, first);
}

Foam
scalarCall(unsigned family, unsigned width, unsigned operation,
           const Trees &arguments)
{
        FoamOp selector = 0;
        bool   encoded = foamOpEncode(family, width, 0, operation, selector);
        FoamOpInfo info{};
        assert(encoded && foamOpInfo(selector,info));
        Foam result = foamNewEmpty(FOAM_BCall, arguments.size() + 1);
        result->foamBCall.op = selector;
        for (unsigned i = 0; i < arguments.size(); ++i)
                result->foamBCall.argv[i] = arguments[i];
        return result;
}
Foam
literal(unsigned width, std::uint64_t value)
{
        return aldor::scalar::materialize(
                {FoamTag(FOAM_Bits1 + width), {value, 0}});
}
Foam
sequence(const Trees &statements)
{
        Foam result = foamNewEmpty(FOAM_Seq, statements.size());
        for (unsigned i = 0; i < statements.size(); ++i)
                result->foamSeq.argv[i] = statements[i];
        return result;
}

bool
combine(BBlock block, const FoamChainUseDef &uses, FoamBox formats,
        FoamBox locals, const aldor::scalar::Target &target)
{
        Foam seq = block->code;
        for (int later = 0; later < foamArgc(seq); ++later) {
                Carry second, first;
                Trees copies;
                if (!carry(seq->foamSeq.argv[later], second) ||
                    !origin(second.call->foamBCall.argv[0], uses, first,
                            copies) ||
                    first.call->foamBCall.op != second.call->foamBCall.op)
                        continue;
                unsigned width = foamOpWidth(first.call->foamBCall.op);
                if (width >= FOAM_OP_WIDTH_MASK)
                        continue;
                int earlier = -1;
                for (int i = 0; i < later; ++i)
                        if (seq->foamSeq.argv[i] == first.statement)
                                earlier = i;
                if (earlier < 0)
                        continue;
                bool legal = true;
                for (Foam c : copies) {
                        bool found = false;
                        for (int i = earlier + 1; i < later; ++i)
                                found |= seq->foamSeq.argv[i] == c;
                        legal &= found;
                }
                std::set<AInt> changed;
                writes(first.statement->foamSet.lhs, changed);
                std::set<AInt> earlyOutputs = {second.low->foamLoc.index,
                                               second.carry->foamLoc.index};
                // Moving the later results earlier must not overwrite an input
                // of the first operation or a previous value read in the gap.
                legal &= !mentions(first.call, earlyOutputs);
                for (int i = earlier + 1; i < later && legal; ++i) {
                        Foam statement = seq->foamSeq.argv[i];
                        legal = foamTag(statement) == FOAM_Set &&
                                foamTag(statement->foamSet.lhs) == FOAM_Loc &&
                                pureScalar(statement->foamSet.rhs,
                                           block->graph->prog, formats->initial,
                                           target) &&
                                !mentions(statement, earlyOutputs);
                        if (legal)
                                writes(statement->foamSet.lhs, changed);
                }
                for (int input = 1; input < 3; ++input) {
                        legal &= pureScalar(first.call->foamBCall.argv[input],
                                            block->graph->prog,
                                            formats->initial, target) &&
                                 pureScalar(second.call->foamBCall.argv[input],
                                            block->graph->prog,
                                            formats->initial, target) &&
                                 !mentions(second.call->foamBCall.argv[input],
                                           changed);
                }
                legal &= pureScalar(first.call->foamBCall.argv[0],
                                    block->graph->prog, formats->initial,
                                    target);
                if (!legal)
                        continue;

                FoamTag wide = FoamTag(FOAM_Bits1 + width + 1);
                int     low = fboxAdd(locals,
                                      foamNewDecl(wide, strCopy("coalescedLow"),
                                                  emptyFormatSlot));
                int     high =
                        fboxAdd(locals, foamNewDecl(FOAM_Bits1,
                                                    strCopy("coalescedCarry"),
                                                    emptyFormatSlot));
                Foam format = foamNewEmpty(FOAM_DDecl, 3);
                format->foamDDecl.usage = FOAM_DDecl_Multi;
                format->foamDDecl.argv[0] =
                        foamNewDecl(wide, strCopy("low"), emptyFormatSlot);
                format->foamDDecl.argv[1] = foamNewDecl(
                        FOAM_Bits1, strCopy("carry"), emptyFormatSlot);
                int   fmt = fboxAdd(formats, format);
                Trees operands = {foamCopy(first.call->foamBCall.argv[0])};
                for (int input = 1; input < 3; ++input)
                        operands.push_back(scalarCall(
                                1, width + 1, 36,
                                {foamCopy(second.call->foamBCall.argv[input]),
                                 foamCopy(first.call->foamBCall.argv[input])}));
                Foam wideCall = scalarCall(
                        1, width + 1, foamOpOperation(first.call->foamBCall.op),
                        operands);
                Trees output;
                Nodes removed(copies.begin(), copies.end());
                removed.insert(second.statement);
                for (int i = 0; i < foamArgc(seq); ++i) {
                        Foam statement = seq->foamSeq.argv[i];
                        if (i == earlier) {
                                output.push_back(foamNewSet(
                                        foamNew(FOAM_Values, 2, foamNewLoc(low),
                                                foamNewLoc(high)),
                                        foamNewMFmt(fmt, wideCall)));
                                output.push_back(foamNewSet(
                                        foamCopy(first.low),
                                        scalarCall(8, width, 18 + width + 1,
                                                   {foamNewLoc(low)})));
                                output.push_back(foamNewSet(
                                        foamCopy(second.low),
                                        scalarCall(
                                                8, width, 18 + width + 1,
                                                {scalarCall(
                                                        1, width + 1, 10,
                                                        {foamNewLoc(low),
                                                         literal(6,
                                                                 1u << width)})})));
                                output.push_back(
                                        foamNewSet(foamCopy(second.carry),
                                                   foamNewLoc(high)));
                        }
                        else if (!removed.count(statement))
                                output.push_back(statement);
                }
                // Existing trees remain referenced until the new Seq is installed;
                // release only the old container, not moved statement subtrees.
                block->code = sequence(output);
                foamFreeNode(seq);
                return true;
        }
        return false;
}

Foam
finish(FoamBox box)
{
        if (box->l)
                return fboxMake(box); // consumes the box
        Foam original = box->initial;
        fboxFree(box);
        return original;
}
}

// Both ordinary unit optimization and late native scheduling use the same
// carry legality proof. The caller owns the append-only shared format table.
bool
coalesceProg(Foam program, Foam *unitFormats,
             const aldor::scalar::Target &target)
{
        if (foamTag(program) != FOAM_Prog ||
            !ofUseDefSupported(program->foamProg.body))
                return false;
        bool      changed = false;
        FoamBox   formats = fboxNew(*unitFormats);
        FoamBox   locals = fboxNew(program->foamProg.locals);
        FlowGraph graph = flogFrProg(program, FLOG_UniqueExit);
        // Every successful round reduces the number of carry operations.
        for (;;) {
                if (!usedefChainsFrFlog(graph, UD_OUTPUT_UdList))
                        break;
                FoamChainUseDef uses(graph, *unitFormats, target);
                bool            rewritten = false;
                flogIter(graph, b, {
                        if (!rewritten)
                                rewritten = combine(b, uses, formats, locals,
                                                    target);
                });
                usedefChainsFreeFrFlog(graph);
                if (!rewritten)
                        break;
                program->foamProg.locals = finish(locals);
                locals = fboxNew(program->foamProg.locals);
                *unitFormats = finish(formats);
                formats = fboxNew(*unitFormats);
                changed = true;
        }
        program->foamProg.locals = finish(locals);
        flogToProg(graph);
        *unitFormats = finish(formats);
        return changed;
}

bool
coalesceUnit(Foam unit, const aldor::scalar::Target &target)
{
        bool changed = false;
        Foam definitions = unit->foamUnit.defs;
        for (int i = 0; i < foamArgc(definitions); ++i)
                changed |=
                        coalesceProg(definitions->foamDDef.argv[i]->foamDef.rhs,
                                     &unit->foamUnit.formats, target);
        return changed;
}
