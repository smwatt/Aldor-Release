/*****************************************************************************
 *
 * of_chain.cpp: Advisory threaded-arithmetic chain discovery.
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
 * Advisory threaded-arithmetic chain discovery.
 *
 *   (r0,c1) := AddCarry(c0,a0,b0)
 *   c2 := c1
 *   (r1,c3) := AddCarry(c2,a1,b1)
 *
 * publishes AddCarryChain(c0,a0,b0,1,First) and
 * AddCarryChain(c2,a1,b1,1,Last) when the existing reaching
 * definitions prove a unique, single-use connection through transparent copies.
 * Longer paths receive Middle positions. ChainId is a procedure-local literal
 * Bits32; position uses Bits2 (Single=0, First=1, Middle=2, Last=3). ID0/Single
 * is independent execution. Historical selectors and single-hint signatures
 * retain their arities and semantics; compatible Chain selectors add two
 * separate operands. IDs identify plans, not global mutable state or implicit
 * processor flags. Interleaved chains receive distinct IDs; a backend unable to
 * retain both flag states materializes the ordinary mathematical carry values.
 * This is mathematical VALUE flow: Bits1
 * carry/borrow is different from the full-word state of MulAdd or division.
 * The authoritative builtin registry identifies input/output positions and state
 * kind. Neither operation names nor a particular library appear in this pass.
 *
 * A hint changes no result and licenses no memory motion. Loads/stores may remain
 * between hinted operations. Native lowering must prove separately whether it
 * can compose them; otherwise the ordinary individual implementations execute.
 * Explicit calls and unknown effects terminate discovery. Conversions can still
 * hide runtime transport; hints certify value flow, not a call/GC-free region.
 * The emitter independently checks that stronger condition. A shared
 * single-use proof also serves width coalescing, preventing divergent rules for
 * intermediate carry uses, aliases and representation-preserving copies.
 *
 * Run after the final inlining, loop expansion, optional width coalescing,
 * cleanup and scalar emission. Discard and recompute static hints on each run;
 * optimization passes need not maintain stale chain facts independently. Dynamic
 * hint expressions are retained and evaluated, never silently discarded. The
 * C-only scheduled branch invokes this same pass after changing its order.
 * Renumbering is cheap compiler work; identifiers cause no runtime lookup.
 * Explicit/stale IDs are discarded and regenerated, never trusted as proofs.
 *
 * Flag composition initially handles straight-line basic-block connections.
 * The division extension below uses the same operation metadata and reaching
 * definition authority, plus MUST equal-value facts over the CFG. Its late
 * invocation on GenC's private scheduled/peeled FOAM publishes IDs before C
 * emission; GenC itself does not reconstruct identity or divisor grouping.
 * It does not carry native flags across a CFG edge, infer alias independence,
 * reorder memory, or require a new computational type or AO instruction.
 */
#include "of_chain.h"
#include "flog.h"
#include "usedef.h"
#include "of_util.h"
#include "foamscalarsem.h"
#include <set>
#include "of_unroll.h"
#include <optional>
#include <tuple>
#include <algorithm>

namespace {
// One eligibility rule for annotation removal/publication: observing a dynamic
// position can have effects, even though its mathematical value is advisory.
// Source/legacy requests remain executable, but neither chain recognition nor
// cached-state publication may delete an expression it has not proved literal.
bool
readChainAnnotations(Foam call, const FoamOpInfo &info, unsigned &id,
                     unsigned &position)
{
        id = 0;
        position = FiChainSingle;
        if (!info.orthogonal || !info.orthogonal->chain.hinted)
                return true;
        aldor::scalar::Constant value;
        if (aldor::scalar::readConstant(
                    call->foamBCall.argv[info.argumentCount() - 1], value) !=
                    aldor::scalar::Refusal::None ||
            value.carrier != FOAM_Bits2)
                return false;
        position = unsigned(value.bits.lo);
        if (info.orthogonal->chain.identified) {
                if (aldor::scalar::readConstant(
                            call->foamBCall.argv[info.argumentCount() - 2],
                            value) != aldor::scalar::Refusal::None ||
                    value.carrier != FOAM_Bits32)
                        return false;
                id = unsigned(value.bits.lo);
        }
        return true;
}
}
bool
foamChainShape(const FoamOpInfo &info, FoamChainShape &out)
{
        if (!info.orthogonal || info.resultCount() != 2)
                return false;
        const auto &metadata = info.orthogonal->chain;
        bool        product = metadata.native == FoamChainNative::MulAdd;
        if (metadata.native != FoamChainNative::Add &&
            metadata.native != FoamChainNative::Sub && !product)
                return false;
        if (metadata.input != 0 || metadata.output != 1 ||
            info.argumentCount() !=
                    (product ? 4u : 3u) + foamChainAnnotations(info))
                return false;
        FoamTag payload = info.argument(1).type,
                state = product ? payload : FOAM_Bits1;
        if (!foamNativeArithmeticWidth(payload) ||
            (product && payload != FOAM_Bits64) ||
            metadata.state !=
                    (product ? FoamChainState::Word : FoamChainState::Bit) ||
            info.argument(0).type != state ||
            info.argument(2).type != payload ||
            (product && info.argument(3).type != payload) ||
            info.result(0).type != payload || info.result(1).type != state)
                return false;
        out = {metadata.native, payload, state, product};
        return true;
}

const FoamChainMetadata &
FoamChainOperation::metadata() const
{
        FoamOpInfo info{};
        bool       valid = foamOpInfo(call->foamBCall.op, info);
        assert(valid && info.orthogonal);
        return info.orthogonal->chain;
}
Foam
FoamChainOperation::input() const
{
        return call->foamBCall.argv[metadata().input];
}
Foam
FoamChainOperation::state() const
{
        return outputs->foamValues.argv[metadata().output];
}

bool
FoamChainUseDef::operation(Foam statement, FoamChainOperation &out)
{
        if (foamTag(statement) != FOAM_Set)
                return false;
        Foam call = foamSkipNonAssoc(statement->foamSet.rhs);
        if (foamTag(call) == FOAM_MFmt)
                call = foamSkipNonAssoc(call->foamMFmt.value);
        if (foamTag(call) != FOAM_BCall || !foamIsNewBuiltin(call))
                return false;
        FoamOpInfo info{};
        if (!foamOpInfo(call->foamBCall.op, info) || !info.orthogonal ||
            info.orthogonal->chain.input < 0 ||
            info.orthogonal->chain.output < 0)
                return false;
        // A dynamic hint may have effects. Ordinary lowering must evaluate it.
        unsigned id, position;
        if (!readChainAnnotations(call, info, id, position))
                return false;
        Foam outputs = statement->foamSet.lhs;
        if (foamTag(outputs) != FOAM_Values ||
            foamArgc(outputs) != int(info.resultCount()))
                return false;
        foamIter(outputs, arg, {
                if (foamTag(*arg) != FOAM_Loc)
                        return false;
        });
        out = {statement, call, outputs};
        return true;
}

void
FoamChainUseDef::reads(Foam f)
{
        if (foamTag(f) == FOAM_Set || foamTag(f) == FOAM_Def) {
                Foam lhs = f->foamSet.lhs;
                if (foamTag(lhs) == FOAM_Values) {
                        foamIter(lhs, a, {
                                if (foamTag(*a) != FOAM_Loc)
                                        reads(*a);
                        });
                }
                else if (foamTag(lhs) != FOAM_Loc)
                        reads(lhs);
                reads(f->foamSet.rhs);
                return;
        }
        if (foamTag(f) == FOAM_Loc) {
                listIter(UdInfo, def, udReachingDefs(f), {
                        ++uses[std::make_pair(udInfoDef(def),
                                              f->foamLoc.index)];
                });
        }
        foamIter(f, a, reads(*a));
}
FoamChainUseDef::FoamChainUseDef(Foam p, Foam fmt,
                                 const aldor::scalar::Target &t)
    : program(p), formats(fmt), target(t)
{
}
FoamChainUseDef::FoamChainUseDef(FlowGraph graph, Foam fmt,
                                 const aldor::scalar::Target &t)
    : FoamChainUseDef(graph->prog, fmt, t)
{
        flogIter(graph, b, reads(b->code));
}

bool
FoamChainUseDef::liveOutsideSuffix(Foam definition, AInt variable, Foam seq,
                                   unsigned after) const
{
        Key  key = {definition, variable};
        auto total = uses.find(key);
        if (total == uses.end())
                return false;
        FoamChainUseDef suffix(program, formats, target);
        for (unsigned i = after + 1; i < unsigned(foamArgc(seq)); ++i)
                suffix.reads(seq->foamSeq.argv[i]);
        auto inside = suffix.uses.find(key);
        // Reads before the final definition can receive it through a back edge.
        // They must count as escapes; merely being in the same block is not
        // enough to discard the loop-carried final value.
        return inside == suffix.uses.end() || inside->second < total->second;
}

Foam
FoamChainUseDef::reference(Foam f) const
{
        for (;;) {
                if (foamTag(f) == FOAM_NonAssoc)
                        f = f->foamNonAssoc.expr;
                else if (foamTag(f) == FOAM_Cast &&
                         ofIsBitPreservingCast(f, program, formats, target))
                        f = f->foamCast.expr;
                else
                        break;
        }
        return foamTag(f) == FOAM_Loc ? f : nullptr;
}
bool
FoamChainUseDef::origin(Foam input, FoamChainOperation &out,
                        FoamChainTrees &copies, bool singleUse) const
{
        Foam ref = reference(input);
        std::set<Foam, FoamChainNodeLess, StoRootAllocator<Foam>> visited;
        while (ref) {
                auto defs = udReachingDefs(ref);
                if (!defs || cdr(defs))
                        return false;
                Foam def = udInfoDef(car(defs));
                if (!visited.insert(def).second)
                        return false;
                auto use = uses.find({def, ref->foamLoc.index});
                if (singleUse && (use == uses.end() || use->second != 1))
                        return false;
                if (operation(def, out))
                        return out.state()->foamLoc.index == ref->foamLoc.index;
                if (foamTag(def) != FOAM_Set ||
                    foamTag(def->foamSet.lhs) != FOAM_Loc)
                        return false;
                copies.push_back(def);
                ref = reference(def->foamSet.rhs);
        }
        return false;
}

namespace {
using Nodes = std::set<Foam, FoamChainNodeLess, StoRootAllocator<Foam>>;
using Positions = std::map<Foam, int, FoamChainNodeLess,
                           StoRootAllocator<std::pair<const Foam, int>>>;
using ChainParents = std::map<Foam, Foam, FoamChainNodeLess,
                              StoRootAllocator<std::pair<const Foam, Foam>>>;
using ChainIdentities =
        std::map<Foam, unsigned, FoamChainNodeLess,
                 StoRootAllocator<std::pair<const Foam, unsigned>>>;
// Remove only statically known, effect-free hints. This also makes repeated
// execution idempotent and restores ordinary selectors for old optimization code.
bool
strip(Foam &f)
{
        bool changed = false;
        foamIter(f, a, { changed |= strip(*a); });
        if (foamTag(f) != FOAM_BCall || !foamIsNewBuiltin(f))
                return changed;
        FoamOpInfo info{};
        foamOpInfo(f->foamBCall.op, info);
        if (!info.orthogonal || !info.orthogonal->chain.hinted)
                return changed;
        foamBuiltinValidate(f);
        unsigned id, position;
        if (!readChainAnnotations(f, info, id, position))
                return changed;
        unsigned annotations = foamChainAnnotations(info);
        Foam     ordinary = foamNewEmpty(FOAM_BCall, foamArgc(f) - annotations);
        ordinary->foamBCall.op = foamChainBase(f->foamBCall.op);
        for (unsigned i = 0; i + annotations < info.argumentCount(); ++i)
                ordinary->foamBCall.argv[i] = f->foamBCall.argv[i];
        for (unsigned i = info.argumentCount() - annotations;
             i < info.argumentCount(); ++i)
                foamFree(f->foamBCall.argv[i]);
        foamFreeNode(f);
        f = ordinary;
        return true;
}
bool
transparent(Foam f)
{
        switch (foamTag(f)) {
        case FOAM_Loc:
        case FOAM_Par:
        case FOAM_NOp:
                return true;
        case FOAM_Set:
        case FOAM_Values:
        case FOAM_MFmt:
        case FOAM_Cast:
        case FOAM_NonAssoc:
        case FOAM_RElt:
        case FOAM_TRElt:
                break;
        case FOAM_BCall: {
                FoamOpInfo info{};
                if (!foamOpInfo(f->foamBCall.op, info) ||
                    info.hasSideEffects() ||
                    info.exceptions() != FoamOpException::CannotRaise)
                        return false;
                break;
        }
        default:
                if (!foamIsScalarLiteralTag(foamTag(f)))
                        return false;
        }
        foamIter(f, a, {
                if (!transparent(*a))
                        return false;
        });
        return true;
}
void
publish(FoamChainOperation op, unsigned id, unsigned hint)
{
        FoamOp identified = foamChainIdentified(op.call->foamBCall.op);
        if (identified == op.call->foamBCall.op)
                return;
        Foam call = foamNewEmpty(FOAM_BCall, foamArgc(op.call) + 2);
        call->foamBCall.op = identified;
        for (int i = 0; i < foamBCallArgc(op.call); ++i)
                call->foamBCall.argv[i] = op.call->foamBCall.argv[i];
        call->foamBCall.argv[foamBCallArgc(op.call)] =
                aldor::scalar::materialize({FOAM_Bits32, {id, 0}});
        call->foamBCall.argv[foamBCallArgc(op.call) + 1] =
                aldor::scalar::materialize({FOAM_Bits2, {hint, 0}});
        Foam *slot = &op.statement->foamSet.rhs;
        while (foamTag(*slot) == FOAM_NonAssoc)
                slot = &(*slot)->foamNonAssoc.expr;
        if (foamTag(*slot) == FOAM_MFmt)
                slot = &(*slot)->foamMFmt.value;
        foamFreeNode(*slot);
        *slot = call;
}
}

namespace {
unsigned
maximumChainId(Foam tree, bool includeDivision = true)
{
        unsigned   result = 0;
        FoamOpInfo info{};
        if (foamTag(tree) == FOAM_BCall &&
            foamOpInfo(tree->foamBCall.op, info) && info.orthogonal &&
            info.orthogonal->chain.identified &&
            (includeDivision ||
             info.orthogonal->chain.native != FoamChainNative::Divide)) {
                aldor::scalar::Constant id;
                if (aldor::scalar::readConstant(
                            tree->foamBCall.argv[info.argumentCount() - 2],
                            id) == aldor::scalar::Refusal::None)
                        result = unsigned(id.bits.lo);
        }
        foamIter(tree, a, {
                result = std::max(result, maximumChainId(*a, includeDivision));
        });
        return result;
}
}
static bool
recognizeChains(Foam program, Foam formats, const aldor::scalar::Target &target,
                unsigned &nextId)
{
        if (foamTag(program) != FOAM_Prog ||
            !ofUseDefSupported(program->foamProg.body))
                return false;
        bool      changed = strip(program->foamProg.body);
        FlowGraph graph = flogFrProg(program, FLOG_UniqueExit);
        StoRootVector<std::tuple<FoamChainOperation, unsigned, unsigned>> hints;
        if (usedefChainsFrFlog(graph, UD_OUTPUT_UdList)) {
                FoamChainUseDef proof(graph, formats, target);
                flogIter(graph, block, {
                        Positions                         positions;
                        StoRootVector<FoamChainOperation> ops;
                        Nodes                             incoming;
                        Nodes                             outgoing;
                        ChainParents                      parent;
                        for (int i = 0; i < foamArgc(block->code); ++i) {
                                Foam f = block->code->foamSeq.argv[i];
                                positions[f] = i;
                                FoamChainOperation op;
                                if (FoamChainUseDef::operation(f, op))
                                        ops.push_back(op);
                        }
                        for (const auto &op : ops) {
                                FoamChainOperation first;
                                FoamChainTrees     copies;
                                if (!proof.origin(op.input(), first, copies) ||
                                    !positions.count(first.statement) ||
                                    first.metadata().state !=
                                            op.metadata().state ||
                                    positions[first.statement] >=
                                            positions[op.statement])
                                        continue;
                                bool legal = true;
                                for (Foam c : copies)
                                        legal &=
                                                positions.count(c) &&
                                                positions[c] >
                                                        positions
                                                                [first.statement] &&
                                                positions[c] <
                                                        positions[op.statement];
                                for (int i = positions[first.statement] + 1;
                                     i < positions[op.statement] && legal;
                                     ++i) {
                                        Foam gap = block->code->foamSeq.argv[i];
                                        FoamChainOperation arithmetic;
                                        legal = FoamChainUseDef::operation(
                                                        gap, arithmetic) ||
                                                transparent(gap);
                                }
                                if (legal) {
                                        outgoing.insert(first.statement);
                                        incoming.insert(op.statement);
                                        parent[op.statement] = first.statement;
                                }
                        }
                        ChainIdentities ids;
                        for (const auto &op : ops) {
                                bool before = incoming.count(op.statement);
                                bool after = outgoing.count(op.statement);
                                if (before || after) {
                                        Foam root = op.statement;
                                        while (parent.count(root))
                                                root = parent[root];
                                        auto id = ids.emplace(root, nextId);
                                        if (id.second)
                                                ++nextId;
                                        hints.emplace_back(
                                                op, id.first->second,
                                                before ? (after ? FiChainMiddle
                                                                : FiChainLast)
                                                       : FiChainFirst);
                                }
                        }
                });
                usedefChainsFreeFrFlog(graph);
        }
        // Publish only after clearing old use-def lists; new nodes must never
        // inherit pointers into obsolete dependency annotations.
        for (const auto &[op, id, hint] : hints)
                publish(op, id, hint);
        changed |= !hints.empty();
        flogToProg(graph);
        auto singles = [&](auto &&self, Foam &tree) -> void {
                foamIter(tree, a, self(self, *a));
                FoamOpInfo info{};
                if (foamTag(tree) != FOAM_BCall ||
                    !foamOpInfo(tree->foamBCall.op, info) || !info.orthogonal ||
                    info.orthogonal->chain.hinted ||
                    info.orthogonal->chain.identifiedOperation >
                            FOAM_OP_OPERATION_MASK)
                        return;
                Foam replacement = foamNewEmpty(FOAM_BCall, foamArgc(tree) + 2);
                replacement->foamBCall.op =
                        foamChainIdentified(tree->foamBCall.op);
                for (unsigned i = 0; i < info.argumentCount(); ++i)
                        replacement->foamBCall.argv[i] =
                                tree->foamBCall.argv[i];
                replacement->foamBCall.argv[info.argumentCount()] =
                        aldor::scalar::materialize({FOAM_Bits32, {0, 0}});
                replacement->foamBCall.argv[info.argumentCount() + 1] =
                        aldor::scalar::materialize(
                                {FOAM_Bits2, {FiChainSingle, 0}});
                foamFreeNode(tree);
                tree = replacement;
                changed = true;
        };
        singles(singles, program->foamProg.body);
        return changed;
}
bool
chainProg(Foam program, Foam formats, const aldor::scalar::Target &target)
{
        unsigned nextId = 1;
        return recognizeChains(program, formats, target, nextId);
}
void
chainStripUnit(Foam unit)
{
        foamIter(unit->foamUnit.defs, d, {
                if (foamTag(*d) == FOAM_Def &&
                    foamTag((*d)->foamDef.rhs) == FOAM_Prog)
                        strip((*d)->foamDef.rhs->foamProg.body);
        });
}
bool
chainUnit(Foam unit, const aldor::scalar::Target &target)
{
        bool changed = false;
        foamIter(unit->foamUnit.defs, d, {
                if (foamTag(*d) == FOAM_Def)
                        changed |= chainProg((*d)->foamDef.rhs,
                                             unit->foamUnit.formats, target);
        });
        NativeChainPlans plans;
        plans.build(unit, target, false);
        return changed || !plans.calls.empty();
}
bool
chainIdentity(Foam call, unsigned &id, unsigned &position)
{
        FoamOpInfo info{};
        if (foamTag(call) != FOAM_BCall ||
            !foamOpInfo(call->foamBCall.op, info) || !info.orthogonal ||
            !info.orthogonal->chain.identified)
                return false;
        return readChainAnnotations(call, info, id, position);
}
unsigned
chainNextId(Foam tree)
{
        return maximumChainId(tree) + 1;
}
void
chainSequence(Foam program, Foam formats, Foam *sequence,
              const aldor::scalar::Target &target, unsigned &nextId)
{
        // The scheduled sequence is straight-line. Borrow its statements in a
        // temporary program header, with a private return for the CFG builder.
        Foam temp = foamCopyNode(program),
             body = foamNewEmpty(FOAM_Seq, foamArgc(*sequence) + 1);
        for (int i = 0; i < foamArgc(*sequence); ++i)
                body->foamSeq.argv[i] = (*sequence)->foamSeq.argv[i];
        body->foamSeq.argv[foamArgc(*sequence)] =
                foamNewReturn(foamNew(FOAM_Values, 0));
        temp->foamProg.body = body;
        temp->foamProg.nLabels = 0;
        temp->foamProg.retType = FOAM_NOp;
        temp->foamProg.format = emptyFormatSlot;
        recognizeChains(temp, formats, target, nextId);
        Foam           result = temp->foamProg.body;
        FoamChainTrees statements;
        foamIter(result, a, {
                if (foamTag(*a) != FOAM_Label && foamTag(*a) != FOAM_Return)
                        statements.push_back(*a);
        });
        Foam published = foamNewEmpty(FOAM_Seq, statements.size());
        for (unsigned i = 0; i < statements.size(); ++i)
                published->foamSeq.argv[i] = statements[i];
        foamFreeNode(*sequence);
        *sequence = published;
        // Parameter/local declarations belong to the real program, not temp.
        foamFreeNode(result);
        foamFreeNode(temp);
}

/* Backend-local cached arithmetic is proved from ordinary FOAM value flow.
 * No new mathematical/state operand, result, type or AO layout is introduced.
 * Compatible selectors carry only the separate identity/position annotations.
 *
 * For DivStep, the registry independently identifies its invariant divisor and
 * mathematical remainder input/output. A native state cell is private to one
 * procedure-local positive ChainId. Evolving remainder dependencies distinguish
 * interleaved chains even when divisors are equal. Isolated independent steps
 * may share only preparation, with their unrelated incoming hi revalidated.
 * Its current divisor/remainder relations
 * are MUST facts: copies extend equal-value reference sets, writes crush names,
 * and CFG joins intersect the sets. Thus divisor preparation may survive an
 * independent numerator, while normalized-remainder reuse additionally requires
 * hi_current = r_previous. Neither a source hint nor matching variable names
 * alone establishes either fact. Unknown calls and nested assignments break
 * reuse conservatively; ordinary memory operations remain in original order.
 *
 * A two-block natural loop may have exactly its first iteration peeled using
 * the general utility in of_unroll.cpp. The first executed operation establishes
 * backend state; the original loop becomes its continuation. Empty execution,
 * reentry, effects and aliasing retain sequential semantics. No induction or
 * memory-disjointness assumption is needed. This is a private C-emission choice;
 * portable AO and other backends retain the mathematical operations unchanged.
 *
 * The native helper is selected only for groups with proved reuse somewhere.
 * Absent applicability it independently prepares/executes the exact operation.
 * IDs/positions are published in ordinary FOAM. Additional backend applicability
 * facts belong to this shared proof, not a second GenC identity recognizer.
 * Each activation receives a persistent local cell outside the recyclable C
 * statement-temporary pool; recursion and repeated invocations cannot share it.
 * The same program may emit multiple C bodies, each with its own declarations.
 * Temporary C safety copies copy annotations and retire them before explicit
 * free; rooting a pointer does not protect it against explicit destruction.
 * All physical state and instruction knowledge remain in the builtin machinery.
 * Analysis is width-independent; target capability and profitability are separate.
 */
namespace {
struct AuxiliaryReference {
        int           kind{}, index{};
        unsigned      width{};
        std::uint64_t low{}, high{};
        auto
        key() const
        {
                return std::tie(kind, index, width, low, high);
        }
        bool
        operator<(const AuxiliaryReference &b) const
        {
                return key() < b.key();
        }
        bool
        operator==(const AuxiliaryReference &b) const
        {
                return key() == b.key();
        }
};
using AuxiliaryReferences = std::set<AuxiliaryReference>;
struct AuxiliaryRelation {
        unsigned            width{};
        AuxiliaryReferences divisor, remainder;
        bool
        operator==(const AuxiliaryRelation &b) const
        {
                return width == b.width && divisor == b.divisor &&
                       remainder == b.remainder;
        }
};
using AuxiliaryRelations = std::map<int, AuxiliaryRelation>;
using AuxiliaryDefinitions = std::set<std::pair<int, int>>;
std::optional<AuxiliaryReference>
auxiliaryReference(Foam value, unsigned width, Foam program, Foam formats,
                   const aldor::scalar::Target &target)
{
        for (;;) {
                if (foamTag(value) == FOAM_NonAssoc)
                        value = value->foamNonAssoc.expr;
                else if (foamTag(value) == FOAM_Cast &&
                         ofIsBitPreservingCast(value, program, formats, target))
                        value = value->foamCast.expr;
                else
                        break;
        }
        if (foamTag(value) == FOAM_Loc || foamTag(value) == FOAM_Par) {
                FoamTag type =
                        foamExprType(value, program, formats, NULL, NULL, NULL);
                if (foamRepresentationWidth(type, target) != width)
                        return {};
                return AuxiliaryReference{foamTag(value),
                                          int(foamArgv(value)[0].data), width,
                                          0, 0};
        }
        aldor::scalar::Constant c;
        if (aldor::scalar::readConstant(value, c, target) ==
                    aldor::scalar::Refusal::None &&
            foamRepresentationWidth(c.carrier, target) == width)
                return AuxiliaryReference{-1, 0, width, c.bits.lo, c.bits.hi};
        return {};
}
int
auxiliaryLocal(Foam value)
{
        value = foamSkipNonAssoc(value);
        return foamTag(value) == FOAM_Loc ? int(value->foamLoc.index) : -1;
}
AuxiliaryReferences
auxiliaryIntersection(const AuxiliaryReferences &a,
                      const AuxiliaryReferences &b)
{
        AuxiliaryReferences result;
        std::set_intersection(a.begin(), a.end(), b.begin(), b.end(),
                              std::inserter(result, result.end()));
        return result;
}
AuxiliaryRelations
auxiliaryIntersection(const AuxiliaryRelations &a, const AuxiliaryRelations &b)
{
        AuxiliaryRelations result;
        for (const auto &[slot, x] : a) {
                auto found = b.find(slot);
                if (found == b.end() || x.width != found->second.width)
                        continue;
                AuxiliaryRelation r{
                        x.width,
                        auxiliaryIntersection(x.divisor, found->second.divisor),
                        auxiliaryIntersection(x.remainder,
                                              found->second.remainder)};
                if (!r.divisor.empty())
                        result.emplace(slot, std::move(r));
        }
        return result;
}
void
auxiliaryDefinitions(Foam lhs, std::set<std::pair<int, int>> &definitions)
{
        if (foamTag(lhs) == FOAM_Loc || foamTag(lhs) == FOAM_Par)
                definitions.insert({foamTag(lhs), int(foamArgv(lhs)[0].data)});
        else if (foamTag(lhs) == FOAM_Values)
                foamIter(lhs, a, auxiliaryDefinitions(*a, definitions));
}
void
auxiliaryKill(AuxiliaryRelations                  &relations,
              const std::set<std::pair<int, int>> &definitions)
{
        for (const auto &[kind, index] : definitions) {
                for (auto &[slot, r] : relations)
                        for (auto *refs : {&r.divisor, &r.remainder})
                                for (auto i = refs->begin(); i != refs->end();)
                                        if (i->kind == kind &&
                                            i->index == index)
                                                i = refs->erase(i);
                                        else
                                                ++i;
        }
}
bool
auxiliaryCallBarrier(Foam value)
{
        if (foamTag(value) == FOAM_CCall || foamTag(value) == FOAM_OCall ||
            foamTag(value) == FOAM_PCall)
                return true;
        foamIter(value, a, {
                if (auxiliaryCallBarrier(*a))
                        return true;
        });
        return false;
}
struct CachedOperation {
        Foam       call{}, outputs{};
        FoamOpInfo info{};
        unsigned   slot{};
};
bool
cachedOperation(Foam statement, CachedOperation &out)
{
        if (foamTag(statement) != FOAM_Set ||
            foamTag(statement->foamSet.lhs) != FOAM_Values)
                return false;
        Foam call = foamSkipNonAssoc(statement->foamSet.rhs);
        if (foamTag(call) == FOAM_MFmt)
                call = foamSkipNonAssoc(call->foamMFmt.value);
        FoamOpInfo info{};
        if (!foamIsNewBuiltin(call) || !foamOpInfo(call->foamBCall.op, info) ||
            !info.orthogonal)
                return false;
        unsigned id, position;
        if (!readChainAnnotations(call, info, id, position))
                return false;
        const auto &m = info.orthogonal->chain;
        if (m.native != FoamChainNative::Divide || m.invariant < 0 ||
            m.input < 0 || m.output < 0 || info.resultCount() != 2 ||
            foamArgc(statement->foamSet.lhs) != 2)
                return false;
        FoamTag payload = info.argument(0).type;
        if (!foamNativeArithmeticWidth(payload))
                return false;
        for (unsigned i = 0; i < 3; ++i)
                if (info.argument(i).type != payload)
                        return false;
        for (unsigned i = 0; i < 2; ++i)
                if (info.result(i).type != payload ||
                    foamTag(statement->foamSet.lhs->foamValues.argv[i]) !=
                            FOAM_Loc)
                        return false;
        out.call = call;
        out.outputs = statement->foamSet.lhs;
        out.info = info;
        return true;
}
void
cachedDefinitions(Foam tree, AuxiliaryDefinitions &definitions)
{
        if (foamTag(tree) == FOAM_Set || foamTag(tree) == FOAM_Def)
                auxiliaryDefinitions(tree->foamSet.lhs, definitions);
        foamIter(tree, a, cachedDefinitions(*a, definitions));
}
AuxiliaryRelations
cachedTransfer(Foam code, AuxiliaryRelations relations, Foam program,
               Foam formats, const aldor::scalar::Target &target,
               NativeChainPlans::Map &calls, bool record)
{
        for (int at = 0; at < foamArgc(code); ++at) {
                Foam                 statement = code->foamSeq.argv[at];
                AuxiliaryDefinitions definitions;
                cachedDefinitions(statement, definitions);
                bool assignment = foamTag(statement) == FOAM_Set ||
                                  foamTag(statement) == FOAM_Def;
                if (auxiliaryCallBarrier(statement))
                        relations.clear();
                if (!assignment) {
                        auxiliaryKill(relations, definitions);
                        continue;
                }
                Foam            lhs = statement->foamSet.lhs,
                                rhs = foamSkipNonAssoc(statement->foamSet.rhs);
                CachedOperation op;
                bool            operation = cachedOperation(statement, op);
                auto planned = operation ? calls.find(op.call) : calls.end();
                std::optional<AuxiliaryRelation> produced;
                unsigned                         slot = 0;
                if (planned != calls.end()) {
                        const auto &m = op.info.orthogonal->chain;
                        unsigned    width =
                                foamFixedBitWidth(op.info.argument(0).type);
                        slot = planned->second.slot;
                        auto d = auxiliaryReference(
                                op.call->foamBCall.argv[m.invariant], width,
                                program, formats, target);
                        auto hi = auxiliaryReference(
                                op.call->foamBCall.argv[m.input], width,
                                program, formats, target);
                        auto     prior = relations.find(slot);
                        unsigned facts = 0;
                        // An expression assignment can change an earlier operand
                        // during left-to-right argument reception. Reinitialize;
                        // all mathematical evaluation still occurs normally.
                        AuxiliaryDefinitions nested;
                        cachedDefinitions(op.call, nested);
                        if (!nested.empty()) {
                                relations.clear();
                                prior = relations.end();
                        }
                        if (d && prior != relations.end() &&
                            prior->second.width == width &&
                            prior->second.divisor.count(*d)) {
                                facts = FOAMC_AUX_DIVISOR;
                                if (hi && prior->second.remainder.count(*hi))
                                        facts |= FOAMC_AUX_REMAINDER;
                        }
                        if (record)
                                planned->second.facts = facts;
                        if (d) {
                                produced = AuxiliaryRelation{width, {*d}, {}};
                                if (facts & FOAMC_AUX_DIVISOR)
                                        produced->divisor =
                                                prior->second.divisor;
                                auto r = auxiliaryReference(
                                        op.outputs->foamValues.argv[m.output],
                                        width, program, formats, target);
                                if (r)
                                        produced->remainder.insert(*r);
                        }
                }
                AuxiliaryRelations before = relations;
                auxiliaryKill(relations, definitions);
                if (foamTag(lhs) == FOAM_Loc) {
                        for (auto &[cell, r] : relations) {
                                auto old = before.find(cell);
                                if (old == before.end())
                                        continue;
                                auto from = auxiliaryReference(
                                        rhs, r.width, program, formats, target);
                                auto to = auxiliaryReference(
                                        lhs, r.width, program, formats, target);
                                if (from && to) {
                                        if (old->second.divisor.count(*from))
                                                r.divisor.insert(*to);
                                        if (old->second.remainder.count(*from))
                                                r.remainder.insert(*to);
                                }
                        }
                }
                if (produced) {
                        for (auto i = produced->divisor.begin();
                             i != produced->divisor.end();)
                                if (definitions.count({i->kind, i->index}))
                                        i = produced->divisor.erase(i);
                                else
                                        ++i;
                        if (!produced->divisor.empty())
                                relations[slot] = std::move(*produced);
                }
        }
        return relations;
}
bool
cachedLoop(Loop loop, Foam formats, const aldor::scalar::Target &target)
{
        if (lpNumBlocksInLoop(loop) != 2)
                return false;
        BBlock h = loop->header, b = nullptr;
        if (h->kind != FOAM_If || foamArgc(h->code) != 1)
                return false;
        listIter(BBlock, block, loop->blockList, {
                if (block != h)
                        b = block;
        });
        if (!b || b->kind != FOAM_Goto || bbExitC(b) != 1 ||
            bbExit(b, 0) != h || auxiliaryCallBarrier(b->code))
                return false;
        AuxiliaryDefinitions definitions;
        cachedDefinitions(b->code, definitions);
        // Bounded code growth is a profitability policy, not an arithmetic proof.
        if (foamArgc(b->code) > 80)
                return false;
        for (int i = 0; i < foamArgc(b->code); ++i) {
                CachedOperation op;
                if (!cachedOperation(b->code->foamSeq.argv[i], op))
                        continue;
                unsigned w = foamFixedBitWidth(op.info.argument(0).type);
                auto     d = auxiliaryReference(
                        op.call->foamBCall
                                .argv[op.info.orthogonal->chain.invariant],
                        w, loop->graph->prog, formats, target);
                if (d && !definitions.count({d->kind, d->index}))
                        return true;
        }
        return false;
}
}
void
NativeChainPlans::build(Foam unit, const aldor::scalar::Target &target,
                        bool peel, unsigned firstId)
{
        for (int definition = 0; definition < foamArgc(unit->foamUnit.defs);
             ++definition) {
                Foam def = unit->foamUnit.defs->foamDDef.argv[definition];
                Foam program = def->foamDef.rhs;
                if (foamTag(program) != FOAM_Prog)
                        continue;
                bool present = false;
                foamIter(program->foamProg.body, s, {
                        CachedOperation op;
                        present |= cachedOperation(*s, op);
                });
                if (!present)
                        continue;
                // flogFrProg consumes the old Seq container. Read procedure
                // annotation identities before transferring body ownership.
                unsigned nextId = std::max(
                        firstId,
                        maximumChainId(program->foamProg.body, false) + 1);
                FlowGraph  graph = flogFrProg(program, FLOG_UniqueExit);
                Dominators dom;
                LoopList   loops = lpNaturalLoopsFrFlog(graph, &dom);
                listIter(Loop, loop, loops, {
                        if (peel &&
                            cachedLoop(loop, unit->foamUnit.formats, target))
                                peelFirstIteration(loop);
                });
                listIter(Loop, loop, loops, lpLoopFree(loop));
                listFree(Loop)(loops);
                lpDominatorsFree(dom);
                flogFixEntries(graph);
                using GroupKey = std::pair<AuxiliaryReference, int>;
                using Groups = std::map<GroupKey, unsigned>;
                Groups             groups;
                FoamChainTrees     current;
                std::map<int, int> parents;
                auto               root = [&](int x) {
                        while (parents.count(x) && parents[x] != x)
                                x = parents[x];
                        return x;
                };
                bool useDef = usedefChainsFrFlog(graph, UD_OUTPUT_UdList);
                if (useDef) {
                        FoamChainUseDef proof(graph, unit->foamUnit.formats,
                                              target);
                        flogIter(graph, b, {
                                for (int i = 0; i < foamArgc(b->code); ++i) {
                                        CachedOperation op;
                                        if (!cachedOperation(
                                                    b->code->foamSeq.argv[i],
                                                    op))
                                                continue;
                                        FoamChainOperation prior;
                                        FoamChainTrees     copies;
                                        if (proof.origin(
                                                    op.call->foamBCall.argv
                                                            [op.info.orthogonal
                                                                     ->chain
                                                                     .input],
                                                    prior, copies, false) &&
                                            prior.metadata().native ==
                                                    FoamChainNative::Divide) {
                                                int a = auxiliaryLocal(
                                                        op.outputs->foamValues.argv
                                                                [op.info.orthogonal
                                                                         ->chain
                                                                         .output]);
                                                int c = auxiliaryLocal(
                                                        prior.state());
                                                if (a >= 0 && c >= 0)
                                                        parents[root(a)] =
                                                                root(c);
                                        }
                                }
                        });
                        usedefChainsFreeFrFlog(graph);
                }
                std::set<int> threaded;
                flogIter(graph, b, {
                        for (int i = 0; i < foamArgc(b->code); ++i) {
                                CachedOperation op;
                                if (!cachedOperation(b->code->foamSeq.argv[i],
                                                     op))
                                        continue;
                                unsigned width = foamFixedBitWidth(
                                        op.info.argument(0).type);
                                auto hi = auxiliaryReference(
                                        op.call->foamBCall
                                                .argv[op.info.orthogonal->chain
                                                              .input],
                                        width, program, unit->foamUnit.formats,
                                        target);
                                if (hi && hi->kind == FOAM_Loc)
                                        threaded.insert(root(hi->index));
                        }
                });
                flogIter(graph, b, {
                        for (int i = 0; i < foamArgc(b->code); ++i) {
                                CachedOperation op;
                                if (!cachedOperation(b->code->foamSeq.argv[i],
                                                     op))
                                        continue;
                                unsigned width = foamFixedBitWidth(
                                        op.info.argument(0).type);
                                auto d = auxiliaryReference(
                                        op.call->foamBCall
                                                .argv[op.info.orthogonal->chain
                                                              .invariant],
                                        width, program, unit->foamUnit.formats,
                                        target);
                                if (!d)
                                        continue;
                                int remainder = auxiliaryLocal(
                                        op.outputs->foamValues
                                                .argv[op.info.orthogonal->chain
                                                              .output]);
                                auto entry = groups.emplace(
                                        GroupKey(*d,
                                                 threaded.count(root(remainder))
                                                         ? root(remainder)
                                                         : -1),
                                        nextId);
                                if (entry.second)
                                        ++nextId;
                                calls[op.call] = NativeChainCall(
                                        entry.first->second, 0, program);
                                current.push_back(op.call);
                        }
                });
                std::vector<std::optional<AuxiliaryRelations>> outputs(
                        flogBlockC(graph));
                bool           changed = true;
                unsigned       rounds = 0;
                const unsigned budget =
                        4 * (flogBlockC(graph) + 1) *
                        (foamDDeclArgc(program->foamProg.locals) + 1);
                while (changed && rounds++ < budget) {
                        changed = false;
                        flogIter(graph, b, {
                                std::optional<AuxiliaryRelations> input;
                                if (b == graph->block0)
                                        input = AuxiliaryRelations{};
                                for (unsigned i = 0; i < bbEntryC(b); ++i) {
                                        const auto &prior =
                                                outputs[bbEntry(b, i)->label];
                                        if (!prior)
                                                continue;
                                        input = input ? auxiliaryIntersection(
                                                                *input, *prior)
                                                      : *prior;
                                }
                                if (!input)
                                        continue;
                                auto result =
                                        cachedTransfer(b->code, *input, program,
                                                       unit->foamUnit.formats,
                                                       target, calls, false);
                                if (!outputs[b->label] ||
                                    *outputs[b->label] != result) {
                                        outputs[b->label] = std::move(result);
                                        changed = true;
                                }
                        });
                }
                std::set<unsigned> useful;
                if (!changed) {
                        flogIter(graph, b, {
                                std::optional<AuxiliaryRelations> input;
                                if (b == graph->block0)
                                        input = AuxiliaryRelations{};
                                for (unsigned i = 0; i < bbEntryC(b); ++i) {
                                        const auto &prior =
                                                outputs[bbEntry(b, i)->label];
                                        if (!prior)
                                                continue;
                                        input = input ? auxiliaryIntersection(
                                                                *input, *prior)
                                                      : *prior;
                                }
                                if (input)
                                        cachedTransfer(b->code, *input, program,
                                                       unit->foamUnit.formats,
                                                       target, calls, true);
                        });
                        for (Foam call : current)
                                if (calls[call].facts)
                                        useful.insert(calls[call].slot);
                }
                for (Foam call : current)
                        if (!useful.count(calls[call].slot))
                                calls.erase(call);
                // A block label/order is not execution order. Last is legal
                // only when no successor path (including a cycle) can reach
                // another member of this chain. Multiple terminal arms are OK.
                Nodes terminal;
                flogIter(graph, b, {
                        for (int i = 0; i < foamArgc(b->code); ++i) {
                                CachedOperation op;
                                if (!cachedOperation(b->code->foamSeq.argv[i],
                                                     op) ||
                                    !calls.count(op.call))
                                        continue;
                                unsigned id = calls[op.call].slot;
                                bool     later = false;
                                for (int j = i + 1; j < foamArgc(b->code);
                                     ++j) {
                                        CachedOperation other;
                                        if (cachedOperation(
                                                    b->code->foamSeq.argv[j],
                                                    other) &&
                                            calls.count(other.call) &&
                                            calls[other.call].slot == id)
                                                later = true;
                                }
                                StoRootVector<BBlock> pending;
                                for (unsigned edge = 0; edge < bbExitC(b);
                                     ++edge)
                                        pending.push_back(bbExit(b, edge));
                                std::vector<bool> seen(flogBlockC(graph));
                                while (!pending.empty() && !later) {
                                        BBlock next = pending.back();
                                        pending.pop_back();
                                        if (seen[next->label])
                                                continue;
                                        seen[next->label] = true;
                                        for (int j = 0;
                                             j < foamArgc(next->code); ++j) {
                                                CachedOperation other;
                                                if (cachedOperation(
                                                            next->code->foamSeq
                                                                    .argv[j],
                                                            other) &&
                                                    calls.count(other.call) &&
                                                    calls[other.call].slot ==
                                                            id)
                                                        later = true;
                                        }
                                        for (unsigned edge = 0;
                                             edge < bbExitC(next); ++edge)
                                                pending.push_back(
                                                        bbExit(next, edge));
                                }
                                if (!later)
                                        terminal.insert(op.call);
                        }
                });
                for (Foam call : current)
                        if (calls.count(call) && !calls[call].facts &&
                            terminal.count(call))
                                calls.erase(call);
                def->foamDef.rhs = flogToProg(graph);
                auto annotate = [&](auto &&self, Foam &tree) -> void {
                        auto found = calls.find(tree);
                        if (found != calls.end()) {
                                FoamOpInfo info{};
                                foamOpInfo(tree->foamBCall.op, info);
                                unsigned mathematical =
                                        info.argumentCount() -
                                        foamChainAnnotations(info);
                                Foam replacement = foamNewEmpty(
                                        FOAM_BCall, mathematical + 3);
                                replacement->foamBCall.op =
                                        foamChainIdentified(tree->foamBCall.op);
                                for (unsigned i = 0; i < mathematical; ++i)
                                        replacement->foamBCall.argv[i] =
                                                tree->foamBCall.argv[i];
                                replacement->foamBCall.argv[mathematical] =
                                        aldor::scalar::materialize(
                                                {FOAM_Bits32,
                                                 {found->second.slot, 0}});
                                unsigned position =
                                        !found->second.facts   ? FiChainFirst
                                        : terminal.count(tree) ? FiChainLast
                                                               : FiChainMiddle;
                                replacement->foamBCall.argv[mathematical + 1] =
                                        aldor::scalar::materialize(
                                                {FOAM_Bits2, {position, 0}});
                                for (unsigned i = mathematical;
                                     i < info.argumentCount(); ++i)
                                        foamFree(tree->foamBCall.argv[i]);
                                NativeChainCall plan = found->second;
                                calls.erase(found);
                                calls[replacement] = plan;
                                foamFreeNode(tree);
                                tree = replacement;
                                return;
                        }
                        foamIter(tree, a, self(self, *a));
                };
                annotate(annotate, program->foamProg.body);
        }
}
void
NativeChainPlans::copied(Foam original, Foam copy)
{
        auto i = calls.find(original);
        if (i != calls.end())
                calls[copy] = i->second;
        FoamChainTrees children;
        foamIter(copy, c, children.push_back(*c));
        unsigned child = 0;
        foamIter(original, c, { copied(*c, children[child++]); });
}

void
NativeChainPlans::forget(Foam temporary)
{
        // GenC frees its explicit-return safety copy after emitting one body.
        // Retire its annotations first: rooting a map key does not prevent an
        // explicit foamFree from recycling that address for another program.
        calls.erase(temporary);
        foamIter(temporary, c, forget(*c));
}
