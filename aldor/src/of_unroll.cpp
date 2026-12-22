/*****************************************************************************
 *
 * of_unroll.cpp: Counted-loop expansion, after inlining and
 * representation/copy simplification.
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
 * Counted-loop expansion, after inlining and representation/copy simplification.
 *
 * Recognize an innermost natural loop with a test-only header and one straight
 * body, an invariant scalar limit, and exactly one i := i + 1. For example:
 *
 *   H: if !(i < limit) goto E; B: work(i); i := i+1; goto H
 *
 * becomes, for factor F:
 *
 *   U: if !(i < limit) goto E
 *   D: if unsigned(limit)-unsigned(i) < F goto H
 *   C: { work(i); i := i+1; } repeated F times; goto U
 *   H, B: the original loop, used for the remainder
 *
 * D is reached only after i < limit. Its unsigned subtraction is the exact
 * remaining distance even for a signed interval crossing zero. Testing i+F
 * instead would overflow near the maximum representable value. Distance >= F
 * proves that every copied iteration passes the original test and that none
 * of its unit increments overflows. Empty and short loops use the unchanged
 * exit/remainder paths. All body statements, including aliased memory accesses
 * and loop-carried assignments, retain their original relative order.
 *
 * Legality is deliberately narrower than profitability: comparisons must be
 * ordinary fixed-width Int/Nat LT, neither operand may be changed except the
 * unit induction update, and the header may not contain loads/calls. Ordinary
 * calls and nested control flow in the body are left alone in this initial
 * implementation. Scalar operations retain their exact execution order even
 * when they can raise or have effects. The separate size budget limits code
 * growth; it is not a correctness assumption. This pass does not reorder memory
 * accesses or assert non-aliasing. Subsequent copy propagation and dead-code
 * elimination expose independent expressions and remove administrative copies;
 * arithmetic coalescing and scheduling require their own legality proofs.
 *
 * The natural-loop/dominator infrastructure owns recognition. Graph edges,
 * rather than potentially stale FOAM label operands, own CFG updates. A program
 * info bit prevents expansion of its scalar remainder on repeated optimization
 * or AO import. This is an optimization hint in the existing infoBits field,
 * not an AO-format or execution-semantic change. Conservatively skipping newly
 * inlined loops in an already expanded program is an intentional limitation.
 */
#include "of_unroll.h"
#include "flog.h"
#include "loops.h"
#include "of_util.h"
#include "foamscalarsem.h"
#include <set>

namespace {
using aldor::scalar::Operation;
using Trees = StoRootVector<Foam>;
struct CountedLoop {
        BBlock   header{}, body{}, exit{};
        Foam     induction{}, limit{};
        unsigned widthCode{};
};

Foam
sequence(const Trees &statements)
{
        Foam result = foamNewEmpty(FOAM_Seq, statements.size());
        for (unsigned i = 0; i < statements.size(); ++i)
                result->foamSeq.argv[i] = statements[i];
        return result;
}

// Only peel casts that preserve the entire induction carrier. In particular,
// a truncation to Bits1 is not interchangeable with a Word-valued variable.
Foam
carrier(Foam value, unsigned width, const aldor::scalar::Target &target,
        Foam program, Foam formats)
{
        for (;;) {
                if (foamTag(value) == FOAM_NonAssoc)
                        value = value->foamNonAssoc.expr;
                else if (foamTag(value) == FOAM_Cast &&
                         ofIsBitPreservingCast(value, program, formats,
                                               target) &&
                         foamRepresentationWidth(value->foamCast.type,
                                                 target) == width)
                        value = value->foamCast.expr;
                else
                        return value;
        }
}

bool
variable(Foam value)
{
        return foamTag(value) == FOAM_Loc || foamTag(value) == FOAM_Par;
}
bool
sameVariable(Foam a, Foam b)
{
        return foamTag(a) == foamTag(b) && variable(a) &&
               (foamTag(a) == FOAM_Loc ? a->foamLoc.index == b->foamLoc.index
                                       : a->foamPar.index == b->foamPar.index);
}

// Integer predicates produce canonical 0/1. Administrative casts of that
// result through Word, Bool and Bits1 do not change its truth value.
Foam
comparison(Foam test, bool &negated)
{
        for (;;) {
                if (foamTag(test) == FOAM_NonAssoc)
                        test = test->foamNonAssoc.expr;
                else if (foamTag(test) == FOAM_Cast &&
                         (test->foamCast.type == FOAM_Word ||
                          test->foamCast.type == FOAM_Bool ||
                          test->foamCast.type == FOAM_Bits1))
                        test = test->foamCast.expr;
                else if (foamTag(test) == FOAM_BCall &&
                         foamBCallArgc(test) == 1 &&
                         aldor::scalar::operation(test->foamBCall.op) ==
                                 Operation::Not &&
                         (foamBuiltinResultType(test) == FOAM_Bool ||
                          foamBuiltinResultType(test) == FOAM_Bits1)) {
                        negated = !negated;
                        test = test->foamBCall.argv[0];
                }
                else
                        return test;
        }
}

void
assigned(Foam lhs, std::set<int> &locals, std::set<int> &parameters)
{
        if (foamTag(lhs) == FOAM_Loc)
                locals.insert(lhs->foamLoc.index);
        else if (foamTag(lhs) == FOAM_Par)
                parameters.insert(lhs->foamPar.index);
        else if (foamTag(lhs) == FOAM_Values)
                foamIter(lhs, a, assigned(*a, locals, parameters));
}
bool
modified(Foam value, const std::set<int> &locals,
         const std::set<int> &parameters)
{
        return foamTag(value) == FOAM_Loc
                       ? locals.count(value->foamLoc.index)
                       : parameters.count(value->foamPar.index);
}

// This is shared by construction and its late query. The program-wide
// expanded hint does not certify an individual loop's bound as invariant.
bool
invariantLimit(Foam iv, Foam limit, const aldor::scalar::Target &target)
{
        aldor::scalar::Constant constantLimit;
        bool                    literal =
                aldor::scalar::readConstant(limit, constantLimit, target) ==
                aldor::scalar::Refusal::None;
        return variable(iv) && (variable(limit) || literal) &&
               !sameVariable(iv, limit);
}

bool
ordinaryBody(Foam f, unsigned &cost, bool statement = true)
{
        ++cost;
        switch (foamTag(f)) {
        case FOAM_CCall:
        case FOAM_OCall:
        case FOAM_PCall:
        case FOAM_Prog:
        case FOAM_Throw:
        case FOAM_Catch:
                return false;
        case FOAM_Set:
        case FOAM_Def:
                if (!statement)
                        return false;
                break;
        case FOAM_BCall: {
                FoamOpInfo info{};
                if (!foamOpInfo(f->foamBCall.op, info))
                        return false;
                break;
        }
        default:
                break;
        }
        foamIter(f, a, {
                if (!ordinaryBody(*a, cost, false))
                        return false;
        });
        return true;
}

bool
recognize(Loop loop, unsigned factor, const aldor::scalar::Target &target,
          Foam formats, CountedLoop &out)
{
        if (lpNumBlocksInLoop(loop) != 2)
                return false;
        BBlock h = loop->header, b = nullptr;
        if (h->kind != FOAM_If || foamArgc(h->code) != 1 || bbExitC(h) != 2)
                return false;
        listIter(BBlock, block, loop->blockList, {
                if (block != h)
                        b = block;
        });
        if (!b || b->kind != FOAM_Goto || bbExitC(b) != 1 || bbExit(b, 0) != h)
                return false;
        bool negated = false;
        Foam cmp = comparison(bbLastStat(h)->foamIf.test, negated);
        if (foamTag(cmp) != FOAM_BCall || foamBCallArgc(cmp) != 2 ||
            aldor::scalar::operation(cmp->foamBCall.op) != Operation::LT)
                return false;
        FoamOp op = cmp->foamBCall.op;
        if ((foamOpFamily(op) != 2 && foamOpFamily(op) != 3) ||
            foamOpMode(op) != 0)
                return false;
        unsigned width = 1u << foamOpWidth(op);
        if (width != 32 && width != 64)
                return false;
        Foam iv = carrier(cmp->foamBCall.argv[0], width, target,
                          loop->graph->prog, formats);
        Foam limit = carrier(cmp->foamBCall.argv[1], width, target,
                             loop->graph->prog, formats);
        if (!invariantLimit(iv, limit, target))
                return false;
        if (bbExit(h, negated ? 0 : 1) != b)
                return false;
        BBlock exit = bbExit(h, negated ? 1 : 0);
        if (lpIsBlockInLoop(exit, loop))
                return false;

        std::set<int> locals, parameters;
        unsigned      updates = 0, cost = 0;
        for (int i = 0; i < foamArgc(b->code) - 1; ++i) {
                Foam statement = b->code->foamSeq.argv[i];
                if (!ordinaryBody(statement, cost))
                        return false;
                if (foamTag(statement) != FOAM_Set &&
                    foamTag(statement) != FOAM_Def)
                        continue;
                Foam          lhs = statement->foamSet.lhs;
                std::set<int> statementLocals, statementParameters;
                assigned(lhs, statementLocals, statementParameters);
                if (modified(iv, statementLocals, statementParameters) &&
                    !sameVariable(lhs, iv))
                        return false;
                assigned(lhs, locals, parameters);
                if (!sameVariable(lhs, iv))
                        continue;
                ++updates;
                Foam rhs = carrier(statement->foamSet.rhs, width, target,
                                   loop->graph->prog, formats);
                if (foamTag(rhs) != FOAM_BCall || foamBCallArgc(rhs) != 2 ||
                    aldor::scalar::operation(rhs->foamBCall.op) !=
                            Operation::Add ||
                    foamOpFamily(rhs->foamBCall.op) != foamOpFamily(op) ||
                    foamOpWidth(rhs->foamBCall.op) != foamOpWidth(op) ||
                    foamOpMode(rhs->foamBCall.op) != 0 ||
                    !sameVariable(carrier(rhs->foamBCall.argv[0], width, target,
                                          loop->graph->prog, formats),
                                  iv))
                        return false;
                aldor::scalar::Constant one;
                if (aldor::scalar::readConstant(rhs->foamBCall.argv[1], one,
                                                target) !=
                            aldor::scalar::Refusal::None ||
                    one.bits.lo != 1 || one.bits.hi != 0)
                        return false;
        }
        if (updates != 1 ||
            (variable(limit) && modified(limit, locals, parameters)))
                return false;
        // Body cost includes expression trees, not just statement count. This
        // limits both code growth and the number of simultaneously live values.
        if (cost * factor > 1800)
                return false;
        out = {h, b, exit, iv, limit, foamOpWidth(op)};
        return true;
}

BBlock
block(FlowGraph graph, const Trees &statements)
{
        int    label = flogReserveLabel(graph);
        BBlock result = bbNew(sequence(statements), label);
        flogSetBlock(graph, label, result);
        return result;
}
Foam
naturalCall(unsigned operation, unsigned widthCode, Foam a, Foam b)
{
        FoamOp     selector;
        bool       ok = foamOpEncode(3, widthCode, 0, operation, selector);
        FoamOpInfo info{};
        assert(ok && foamOpInfo(selector,info));
        return foamNew(FOAM_BCall, 3, selector, a, b);
}

void
expand(FlowGraph graph, const CountedLoop &loop, unsigned factor)
{
        FoamTag bits = FoamTag(FOAM_Bits1 + loop.widthCode);
        Foam    remaining = naturalCall(
                1, loop.widthCode, foamNewCast(bits, foamCopy(loop.limit)),
                foamNewCast(bits, foamCopy(loop.induction)));
        Foam count = aldor::scalar::materialize({bits, {factor, 0}});
        Foam shortChunk =
                naturalCall(19, loop.widthCode, remaining, count); // Nat LT
        BBlock distance =
                block(graph, {foamNewIf(shortChunk, loop.header->label)});
        BBlock gate = block(graph, {foamCopy(bbLastStat(loop.header))});
        Trees  statements;
        for (unsigned iteration = 0; iteration < factor; ++iteration)
                for (int i = 0; i < foamArgc(loop.body->code) - 1; ++i)
                        statements.push_back(
                                foamCopy(loop.body->code->foamSeq.argv[i]));
        statements.push_back(foamNewGoto(gate->label));
        BBlock chunk = block(graph, statements);
        // Redirect only external predecessors. The original body-to-header edge
        // is the scalar remainder's back edge and must retain its destination.
        flogIter(graph, predecessor, {
                if (predecessor == loop.body || predecessor == gate ||
                    predecessor == distance || predecessor == chunk)
                        continue;
                for (int edge = 0; edge < bbExitC(predecessor); ++edge)
                        if (bbExit(predecessor, edge) == loop.header)
                                bbSetExit(predecessor, edge, gate);
        });
        if (graph->block0 == loop.header) {
                loop.header->isblock0 = false;
                gate->isblock0 = true;
                graph->block0 = gate;
        }
        bool bodyOnTrue = bbExit(loop.header, 1) == loop.body;
        bbufAdd1(gate->exits, bodyOnTrue ? loop.exit : distance);
        bbufAdd1(gate->exits, bodyOnTrue ? distance : loop.exit);
        bbufAdd1(distance->exits, chunk);
        bbufAdd1(distance->exits, loop.header);
        bbufAdd1(chunk->exits, gate);
}
}

bool
unrollUnit(Foam unit, unsigned factor, const aldor::scalar::Target &target)
{
        if (factor != 2 && factor != 4 && factor != 8)
                return false;
        bool changed = false;
        Foam definitions = unit->foamUnit.defs;
        for (int i = 0; i < foamArgc(definitions); ++i) {
                Foam program = definitions->foamDDef.argv[i]->foamDef.rhs;
                if (foamTag(program) != FOAM_Prog ||
                    (program->foamProg.infoBits & IB_LOOP_EXPANDED))
                        continue;
                FlowGraph  graph = flogFrProg(program, FLOG_UniqueExit);
                Dominators dominators;
                LoopList   loops = lpNaturalLoopsFrFlog(graph, &dominators);
                StoRootVector<CountedLoop> selected;
                listIter(Loop, loop, loops, {
                        CountedLoop candidate;
                        if (recognize(loop, factor, target,
                                      unit->foamUnit.formats, candidate))
                                selected.push_back(candidate);
                });
                listIter(Loop, loop, loops, lpLoopFree(loop));
                listFree(Loop)(loops);
                lpDominatorsFree(dominators);
                for (const auto &loop : selected)
                        expand(graph, loop, factor);
                if (!selected.empty()) {
                        program->foamProg.infoBits |= IB_LOOP_EXPANDED;
                        changed = true;
                }
                definitions->foamDDef.argv[i]->foamDef.rhs = flogToProg(graph);
        }
        return changed;
}

bool
unrollRegion(Loop loop, Foam formats, const aldor::scalar::Target &target,
             UnrolledRegion &out)
{
        if (lpNumBlocksInLoop(loop) != 3)
                return false;
        BBlock header = loop->header;
        if (header->kind != FOAM_If || foamArgc(header->code) != 1 ||
            bbExitC(header) != 2)
                return false;
        bool negated = false;
        Foam test = comparison(bbLastStat(header)->foamIf.test, negated);
        if (foamTag(test) != FOAM_BCall || foamBCallArgc(test) != 2 ||
            aldor::scalar::operation(test->foamBCall.op) != Operation::LT ||
            (foamOpFamily(test->foamBCall.op) != 2 &&
             foamOpFamily(test->foamBCall.op) != 3) ||
            foamOpMode(test->foamBCall.op) != 0)
                return false;
        unsigned code = foamOpWidth(test->foamBCall.op), width = 1u << code;
        if (width != 32 && width != 64)
                return false;
        Foam iv = carrier(test->foamBCall.argv[0], width, target,
                          loop->graph->prog, formats);
        Foam limit = carrier(test->foamBCall.argv[1], width, target,
                             loop->graph->prog, formats);
        if (!invariantLimit(iv, limit, target))
                return false;
        BBlock distance = bbExit(header, negated ? 0 : 1);
        if (lpIsBlockInLoop(bbExit(header, negated ? 1 : 0), loop))
                return false;
        if (!lpIsBlockInLoop(distance, loop) || distance->kind != FOAM_If ||
            foamArgc(distance->code) != 1 || bbExitC(distance) != 2)
                return false;
        bool inverted = false;
        Foam check = comparison(bbLastStat(distance)->foamIf.test, inverted);
        if (inverted || foamTag(check) != FOAM_BCall ||
            foamBCallArgc(check) != 2 ||
            foamOpFamily(check->foamBCall.op) != 3 ||
            foamOpWidth(check->foamBCall.op) != code ||
            aldor::scalar::operation(check->foamBCall.op) != Operation::LT)
                return false;
        Foam remaining = check->foamBCall.argv[0];
        if (foamTag(remaining) != FOAM_BCall || foamBCallArgc(remaining) != 2 ||
            foamOpFamily(remaining->foamBCall.op) != 3 ||
            foamOpWidth(remaining->foamBCall.op) != code ||
            foamOpMode(remaining->foamBCall.op) != 0 ||
            aldor::scalar::operation(remaining->foamBCall.op) !=
                    Operation::Sub ||
            !foamEqual(carrier(remaining->foamBCall.argv[0], width, target,
                               loop->graph->prog, formats),
                       limit) ||
            !sameVariable(carrier(remaining->foamBCall.argv[1], width, target,
                                  loop->graph->prog, formats),
                          iv))
                return false;
        aldor::scalar::Constant count;
        if (aldor::scalar::readConstant(check->foamBCall.argv[1], count,
                                        target) !=
                    aldor::scalar::Refusal::None ||
            count.bits.hi ||
            (count.bits.lo != 2 && count.bits.lo != 4 && count.bits.lo != 8))
                return false;
        BBlock body = bbExit(distance, 0);
        if (!lpIsBlockInLoop(body, loop) || body == header ||
            body == distance || body->kind != FOAM_Goto || bbExitC(body) != 1 ||
            bbExit(body, 0) != header ||
            lpIsBlockInLoop(bbExit(distance, 1), loop))
                return false;
        unsigned advance = 0;
        for (int i = 0; i < foamArgc(body->code) - 1; ++i) {
                Foam statement = body->code->foamSeq.argv[i];
                if (foamTag(statement) != FOAM_Set &&
                    foamTag(statement) != FOAM_Def)
                        continue;
                std::set<int> locals, parameters;
                assigned(statement->foamSet.lhs, locals, parameters);
                if (variable(limit) && modified(limit, locals, parameters))
                        return false;
                if (!modified(iv, locals, parameters))
                        continue;
                if (!sameVariable(statement->foamSet.lhs, iv))
                        return false;
                Foam step = carrier(statement->foamSet.rhs, width, target,
                                    loop->graph->prog, formats);
                if (foamTag(step) != FOAM_BCall || foamBCallArgc(step) != 2 ||
                    foamOpFamily(step->foamBCall.op) !=
                            foamOpFamily(test->foamBCall.op) ||
                    foamOpWidth(step->foamBCall.op) != code ||
                    foamOpMode(step->foamBCall.op) != 0 ||
                    aldor::scalar::operation(step->foamBCall.op) !=
                            Operation::Add ||
                    !sameVariable(carrier(step->foamBCall.argv[0], width,
                                          target, loop->graph->prog, formats),
                                  iv))
                        return false;
                aldor::scalar::Constant amount;
                if (aldor::scalar::readConstant(step->foamBCall.argv[1], amount,
                                                target) !=
                            aldor::scalar::Refusal::None ||
                    amount.bits.hi || amount.bits.lo > count.bits.lo ||
                    advance + amount.bits.lo > count.bits.lo)
                        return false;
                advance += unsigned(amount.bits.lo);
        }
        if (advance != count.bits.lo)
                return false;
        out = {header,
               distance,
               body,
               iv,
               limit,
               remaining,
               unsigned(count.bits.lo),
               code};
        return true;
}

/* General first-iteration peeling. The original loop remains the continuation:
 *
 *   outside -> H(test) -> B(work) -> H
 * becomes
 *   outside -> P(test) -> F(work) -> H(test) -> B(work) -> H.
 *
 * Empty loops still exit at the first test. The first body's statements keep
 * their exact order, including loop-carried values, memory accesses and effects.
 * No induction-width, trip-count, non-aliasing or arithmetic assumption is used.
 * Redirect only external entries; retaining the original back edge is essential
 * for reentry and for avoiding repeated initialization of backend-local state.
 * This utility does not itself justify caching or scheduling. Native consumers
 * separately prove invariant operands and choose whether code growth is useful.
 */
bool
peelFirstIteration(Loop loop)
{
        if (lpNumBlocksInLoop(loop) != 2)
                return false;
        FlowGraph graph = loop->graph;
        BBlock    header = loop->header, body = nullptr;
        if (header->kind != FOAM_If || foamArgc(header->code) != 1 ||
            bbExitC(header) != 2)
                return false;
        listIter(BBlock, b, loop->blockList, {
                if (b != header)
                        body = b;
        });
        if (!body || body->kind != FOAM_Goto || bbExitC(body) != 1 ||
            bbExit(body, 0) != header)
                return false;
        flogFixEntries(graph);
        for (unsigned i = 0; i < bbEntryC(body); ++i)
                if (bbEntry(body, i) != header)
                        return false;
        bool reaches = false;
        for (unsigned i = 0; i < 2; ++i)
                reaches |= bbExit(header, i) == body;
        if (!reaches)
                return false;
        BBlock gate = block(graph, {foamCopy(bbLastStat(header))});
        Trees  statements;
        for (int i = 0; i < foamArgc(body->code) - 1; ++i)
                statements.push_back(foamCopy(body->code->foamSeq.argv[i]));
        statements.push_back(foamNewGoto(header->label));
        BBlock first = block(graph, statements);
        flogIter(graph, p, {
                if (p == gate || p == first || p == header || p == body)
                        continue;
                for (unsigned i = 0; i < bbExitC(p); ++i)
                        if (bbExit(p, i) == header)
                                bbSetExit(p, i, gate);
        });
        if (graph->block0 == header) {
                header->isblock0 = false;
                gate->isblock0 = true;
                graph->block0 = gate;
        }
        for (unsigned i = 0; i < 2; ++i)
                bbufAdd1(gate->exits,
                         bbExit(header, i) == body ? first : bbExit(header, i));
        bbufAdd1(first->exits, header);
        return true;
}
