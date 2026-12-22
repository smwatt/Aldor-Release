/*****************************************************************************
 *
 * of_schedule.cpp: Dependence-preserving scheduling of native counted-loop
 * blocks.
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
 * Dependence-preserving scheduling of native counted-loop blocks.
 *
 * For a block exposed by the general unroller, form local SSA values, extract
 * scalar loads and independent products, and topologically schedule:
 *
 *   x0=load(a[i]); r[i]=f(x0,c); x1=load(a[i+1]); r[i+1]=f(x1,c1)
 *        -> loads; independent products; dependent arithmetic; ordered stores.
 *
 * Local SSA removes false anti/output dependencies; explicit writebacks retain
 * all values observable on the next edge. Data dependencies remain mandatory.
 * Stores retain their original order. This is legal for disjoint streams AND
 * corresponding exact aliases when each original read precedes the matching
 * write. Shifted overlap or a same-element read-after-write uses the original
 * block. Two unequal pointers alone never establish independence.
 *
 * Existing reaching definitions can prove distinct fresh owners, and equal
 * entry lvalues can prove exact aliases. Otherwise native C guards compare
 * actual element-address envelopes, permitting the weaker pointwise property.
 * C emission owns addresses/sizeof: this pass does not reconstruct a layout or
 * assume Word/pointer widths imply structure strides. Metadata reads used in
 * addresses are also protected against stores. Only streams whose first access
 * precedes the first store are admitted, so initial guard addresses are valid
 * whenever the original block is defined. Future addresses are formed as
 * checked integer envelopes, never speculative out-of-range C pointers.
 *
 * Guards are cached once per loop entry, over the complete remaining full-block
 * range. The unroller's authoritative control query supplies its nonoverflowing
 * distance proof. Native-only reset blocks distinguish outer-loop re-entry from
 * back edges. There are no general calls, allocations, exceptions or other mutations in
 * an admitted body; a successful full-range metadata check remains valid until
 * this loop leaves. Failed guards retain every original load/store in order.
 *
 * Legal scalar MulAdd decomposition exposes independent products without
 * changing a mathematical algorithm. If p=b*c, adding full words a and cin to
 * p.lo produces two single-bit carries; p.hi plus their sum is the exact high
 * result because (B-1)^2+2(B-1)=B^2-1. A known zero a omits its addition. The
 * full-word cin is an ordinary operand, never narrowed to a carry bit.
 *
 * Placement is deliberately at the C-emission boundary, on a private unit copy.
 * The plan is compiler-private, not an AO/FOAM instruction or runtime protocol.
 * Hosted/AO output keeps the ordinary program. Existing arithmetic coalescing
 * may run on the reordered branch, using the same legality implementation.
 * Legality precedes profitability: this initial opt-in pass admits only the
 * unroller's straight three-block loops, one contiguous destination stream,
 * affine unit-stride TR fields, and total scalar operations. No comprehensive
 * alias analysis, general software pipelining or default profitability policy.
 *
 * Invariant record metadata is cached once per genuine hot-loop entry. The same
 * full-loop byte-range guards that permit scheduling prove that selected stores
 * cannot change these fields. Cache initialization occurs only after those
 * guards succeed and only when a complete unrolled block will execute; fallback
 * and short/empty loops retain original evaluation. Header/distance operations
 * and accepted bodies contain no GC points, and original owners stay live, so
 * cached addresses remain valid until the existing entry reset. This conveys
 * proven invariance to C without relying on C alias guesses or reloading pointer
 * metadata after each payload store. It introduces no new alias analysis.
 */
#include "of_schedule.h"
#include "of_chain.h"
#include "optfoam.h"
#include "of_unroll.h"
#include "of_coalesce.h"
#include "of_util.h"
#include "of_inlin.h"
#include "inlutil.h"
#include "foamscalarsem.h"
#include "usedef.h"
#include <algorithm>
#include <map>
#include <set>
#include <stdexcept>
#include <functional>

namespace {
using Trees = StoRootVector<Foam>;
using Definitions = std::map<int, Foam, std::less<int>,
                             StoRootAllocator<std::pair<const int, Foam>>>;
struct Refusal {};
struct Index {
        Trees         terms;
        std::uint64_t offset = 0;
};
struct Use {
        unsigned      order;
        std::uint64_t offset;
        bool          write;
};
struct Stream {
        Foam             first{}, base{}, owner{}, cached{};
        Index            index;
        bool             metadata = false, broadcast = false;
        std::vector<Use> uses;
};
struct Node {
        Foam          statement{};
        std::set<int> reads, writes;
        bool load = false, store = false, product = false, address = false;
};

Foam
sequence(const Trees &v)
{
        Foam seq = foamNewEmpty(FOAM_Seq, v.size());
        for (unsigned i = 0; i < v.size(); ++i)
                seq->foamSeq.argv[i] = v[i];
        return seq;
}
Foam
finish(FoamBox box)
{
        if (box->l)
                return fboxMake(box);
        Foam result = box->initial;
        fboxFree(box);
        return result;
}
bool
scalar(FoamTag t)
{
        return foamIsPointerFreeRepresentation(t) || t == FOAM_Word;
}
bool
pointerCarrier(FoamTag t)
{
        return t == FOAM_Word || t == FOAM_Ptr || t == FOAM_Rec ||
               t == FOAM_Arr || t == FOAM_TR;
}
bool
sameTerms(const Trees &a, const Trees &b)
{
        if (a.size() != b.size())
                return false;
        for (unsigned i = 0; i < a.size(); ++i)
                if (!foamEqual(a[i], b[i]))
                        return false;
        return true;
}
void
localReads(Foam f, std::set<int> &out)
{
        if (foamTag(f) == FOAM_Loc)
                out.insert(f->foamLoc.index);
        foamIter(f, a, localReads(*a, out));
}
void
localWrites(Foam f, std::set<int> &out)
{
        if (foamTag(f) == FOAM_Loc)
                out.insert(f->foamLoc.index);
        else if (foamTag(f) == FOAM_Values)
                foamIter(f, a, localWrites(*a, out));
}

class Block {
        Foam                         program, formats;
        Foam                        *unitFormats;
        FoamBox                      locals, extraFormats;
        const aldor::scalar::Target &target;
        const FoamChainUseDef       &useDef;
        UnrolledRegion               region;
        unsigned                     originalLocals, order = 0;
        std::set<int>                modified;
        Definitions                  current, definitions, lastDefinitions;
        std::map<int, unsigned>      lastPositions;
        StoRootVector<Node>          nodes;
        StoRootVector<Stream>        streams;
        Trees                        invariants;
        std::set<int>                invariantLocals;
        bool                         sawStore = false;
        unsigned                     stores = 0;

        int
        temporary(FoamTag type, int format = emptyFormatSlot)
        {
                return fboxAdd(locals,
                               foamNewDecl(type, strCopy("scheduled"), format));
        }
        FoamTag
        type(Foam f) const
        {
                if (foamTag(f) == FOAM_Loc &&
                    f->foamLoc.index >= int(originalLocals))
                        return FoamTag(fboxNth(locals, f->foamLoc.index)
                                               ->foamDecl.type);
                return foamExprType(f, program, formats, locals, nullptr,
                                    nullptr);
        }
        bool
        safeCast(Foam f) const
        {
                if (ofIsBitPreservingCast(f, program, formats, target, locals))
                        return true;
                return target.wordWidth &&
                       target.wordWidth == target.pointerWidth &&
                       pointerCarrier(type(f->foamCast.expr)) &&
                       pointerCarrier(FoamTag(f->foamCast.type));
        }
        Foam
        strip(Foam f) const
        {
                for (;;) {
                        if (foamTag(f) == FOAM_NonAssoc)
                                f = f->foamNonAssoc.expr;
                        else if (foamTag(f) == FOAM_Cast &&
                                 ofIsBitPreservingCast(f, program, formats,
                                                       target, locals))
                                f = f->foamCast.expr;
                        else
                                return f;
                }
        }
        Index
        affine(Foam f, unsigned depth = 0) const
        {
                if (depth > 128)
                        throw Refusal{};
                f = strip(f);
                if (foamTag(f) == FOAM_Loc) {
                        auto it = definitions.find(f->foamLoc.index);
                        if (it != definitions.end())
                                return affine(it->second, depth + 1);
                        if (modified.count(f->foamLoc.index) &&
                            f->foamLoc.index != region.induction->foamLoc.index)
                                throw Refusal{};
                }
                aldor::scalar::Constant c;
                if (aldor::scalar::readConstant(f, c, target) ==
                            aldor::scalar::Refusal::None &&
                    !c.bits.hi)
                        return {{}, c.bits.lo};
                if (foamTag(f) == FOAM_Loc || foamTag(f) == FOAM_Par)
                        return {{f}, 0};
                if (foamTag(f) == FOAM_BCall && foamBCallArgc(f) == 2 &&
                    (foamOpFamily(f->foamBCall.op) == 2 ||
                     foamOpFamily(f->foamBCall.op) == 3) &&
                    foamOpWidth(f->foamBCall.op) == region.widthCode &&
                    foamOpMode(f->foamBCall.op) == 0) {
                        auto op = aldor::scalar::operation(f->foamBCall.op);
                        if (op == aldor::scalar::Operation::Add ||
                            op == aldor::scalar::Operation::Sub) {
                                Index a = affine(f->foamBCall.argv[0],
                                                 depth + 1),
                                      b = affine(f->foamBCall.argv[1],
                                                 depth + 1);
                                if (op == aldor::scalar::Operation::Sub &&
                                    !b.terms.empty())
                                        throw Refusal{};
                                a.offset = op == aldor::scalar::Operation::Add
                                                   ? a.offset + b.offset
                                                   : a.offset - b.offset;
                                a.terms.insert(a.terms.end(), b.terms.begin(),
                                               b.terms.end());
                                std::sort(a.terms.begin(), a.terms.end(),
                                          [](Foam x, Foam y) {
                                                  if (foamTag(x) != foamTag(y))
                                                          return foamTag(x) <
                                                                 foamTag(y);
                                                  return foamArgv(x)[0].data <
                                                         foamArgv(y)[0].data;
                                          });
                                return a;
                        }
                }
                throw Refusal{};
        }
        Foam
        expand(Foam f, unsigned depth = 0) const
        {
                if (depth > 128)
                        throw Refusal{};
                if (foamTag(f) == FOAM_Loc) {
                        auto it = definitions.find(f->foamLoc.index);
                        if (it != definitions.end())
                                return expand(it->second, depth + 1);
                }
                Foam result = foamCopyNode(f);
                foamIter(result, a, *a = expand(*a, depth + 1));
                return result;
        }
        Foam
        freshOwner(Foam f, unsigned depth = 0) const
        {
                if (depth > 32)
                        return nullptr;
                if (foamTag(f) == FOAM_NonAssoc)
                        return freshOwner(f->foamNonAssoc.expr, depth + 1);
                if (foamTag(f) == FOAM_Cast && safeCast(f))
                        return freshOwner(f->foamCast.expr, depth + 1);
                if (foamTag(f) != FOAM_Loc || modified.count(f->foamLoc.index))
                        return nullptr;
                auto defs = udReachingDefs(f);
                if (!defs || cdr(defs))
                        return nullptr;
                Foam definition = udInfoDef(car(defs));
                if (foamTag(definition) != FOAM_Set &&
                    foamTag(definition) != FOAM_Def)
                        return nullptr;
                Foam rhs = definition->foamSet.rhs;
                if (foamTag(rhs) == FOAM_TRNew || foamTag(rhs) == FOAM_ANew ||
                    foamTag(rhs) == FOAM_RNew)
                        return rhs;
                return freshOwner(rhs, depth + 1);
        }
        void
        addNode(Foam statement, bool load = false, bool store = false,
                bool product = false)
        {
                Node n;
                n.statement = statement;
                n.load = load;
                n.store = store;
                n.product = product;
                localReads(statement->foamSet.rhs, n.reads);
                if (store)
                        localReads(statement->foamSet.lhs, n.reads);
                else
                        localWrites(statement->foamSet.lhs, n.writes);
                for (int destination : n.writes)
                        definitions[destination] = statement->foamSet.rhs;
                nodes.push_back(std::move(n));
        }
        bool
        invariantAddress(Foam f) const
        {
                if (foamTag(f) == FOAM_Loc && modified.count(f->foamLoc.index))
                        return false;
                foamIter(f, a, {
                        if (!invariantAddress(*a))
                                return false;
                });
                return true;
        }
        Stream &
        memory(Foam access, Foam original, bool write)
        {
                Foam entry = expand(access);
                bool metadata = foamTag(access) == FOAM_RElt;
                if (write && metadata)
                        throw Refusal{};
                // The full-loop guard is reusable only while its actual base
                // and metadata addresses remain stable. SSA expansion exposes
                // original roots; index induction is handled separately below.
                Foam address =
                        metadata ? entry->foamRElt.expr : entry->foamTRElt.expr;
                if (!invariantAddress(address))
                        throw Refusal{};
                Index index;
                Foam  base;
                bool  broadcast = false;
                if (!metadata) {
                        if (foamTag(access) != FOAM_TRElt)
                                throw Refusal{};
                        index = affine(access->foamTRElt.index);
                        unsigned ivCount = 0;
                        for (Foam term : index.terms)
                                ivCount +=
                                        foamTag(term) == FOAM_Loc &&
                                        term->foamLoc.index ==
                                                region.induction->foamLoc.index;
                        // A scalar coefficient may live in an invariant array
                        // element after ordinary inlining/scalar replacement.
                        // It needs a one-element independence guard, not the
                        // varying stream's remaining-prefix envelope. Never
                        // cache a write or an address changed by the loop.
                        broadcast = ivCount == 0 && !write &&
                                    invariantAddress(entry->foamTRElt.index);
                        if (ivCount != 1 && !broadcast)
                                throw Refusal{};
                        base = entry->foamTRElt.expr;
                }
                Stream *stream = nullptr;
                for (auto &s : streams) {
                        if (s.metadata != metadata || s.broadcast != broadcast)
                                continue;
                        bool same =
                                (metadata || broadcast)
                                        ? foamEqual(s.first, entry)
                                        : s.first->foamTRElt.format ==
                                                          entry->foamTRElt
                                                                  .format &&
                                                  s.first->foamTRElt.field ==
                                                          entry->foamTRElt
                                                                  .field &&
                                                  foamEqual(s.base, base) &&
                                                  sameTerms(s.index.terms,
                                                            index.terms);
                        if (same) {
                                stream = &s;
                                break;
                        }
                }
                if (!stream) {
                        if (sawStore && !write)
                                throw Refusal{};
                        Stream s;
                        s.first = entry;
                        s.base = base;
                        s.index = index;
                        s.metadata = metadata;
                        s.broadcast = broadcast;
                        s.owner =
                                freshOwner(metadata ? original->foamRElt.expr
                                                    : original->foamTRElt.expr);
                        streams.push_back(std::move(s));
                        stream = &streams.back();
                }
                std::uint64_t offset =
                        metadata ? 0 : index.offset - stream->index.offset;
                if (region.widthCode == 5)
                        offset &= UINT32_MAX;
                if (offset >= region.factor)
                        throw Refusal{};
                stream->uses.push_back({order, offset, write});
                if (write) {
                        sawStore = true;
                        ++stores;
                }
                return *stream;
        }
        Foam
        value(Foam f)
        {
                if (foamTag(f) == FOAM_Loc) {
                        auto it = current.find(f->foamLoc.index);
                        return it == current.end() ? foamCopy(f)
                                                   : foamCopy(it->second);
                }
                if (foamTag(f) == FOAM_Par ||
                    foamIsScalarLiteralTag(foamTag(f)))
                        return foamCopy(f);
                int tag = foamTag(f);
                if (tag == FOAM_Cast && !safeCast(f))
                        throw Refusal{};
                if (tag == FOAM_BCall) {
                        FoamOpInfo info{};
                        if (!foamOpInfo(f->foamBCall.op, info) ||
                            info.hasSideEffects() ||
                            info.exceptions() != FoamOpException::CannotRaise)
                                throw Refusal{};
                }
                if (tag != FOAM_Cast && tag != FOAM_NonAssoc &&
                    tag != FOAM_BCall && tag != FOAM_MFmt && tag != FOAM_RElt &&
                    tag != FOAM_TRElt)
                        throw Refusal{};
                Foam result = foamCopyNode(f);
                foamIter(result, a, *a = value(*a));
                if (tag == FOAM_RElt || tag == FOAM_TRElt) {
                        if (!scalar(type(f)))
                                throw Refusal{};
                        Stream &stream = memory(result, f, false);
                        bool invariant = tag == FOAM_RElt || stream.broadcast;
                        if (invariant && stream.cached) {
                                foamFree(result);
                                return foamCopy(stream.cached);
                        }
                        int localIndex = temporary(type(f));
                        if (invariant) {
                                // Cache initialization precedes the scheduled
                                // block. Use the expanded invariant expression
                                // proved by memory(), not fresh address SSA
                                // locals whose definitions still reside there.
                                foamFree(result);
                                result = foamCopy(stream.first);
                        }
                        addNode(foamNewSet(foamNewLoc(localIndex), result),
                                true);
                        if (invariant) {
                                // Existing full-loop independence guards prove
                                // that no selected store changes this invariant
                                // address or its contents. Cache once AFTER the
                                // guard succeeds, never on an empty/short loop.
                                // Record fields and scalar array coefficients
                                // share this proof. Varying payload reads stay
                                // in the scheduled block.
                                invariants.push_back(nodes.back().statement);
                                nodes.pop_back();
                                invariantLocals.insert(localIndex);
                                stream.cached = foamNewLoc(localIndex);
                        }
                        return foamNewLoc(localIndex);
                }
                return result;
        }
        // Expose the product independently of its full-word accumulation.
        // Both addends remain ordinary words. Only overflow results are Bits1.
        Foam
        scalarCall(unsigned family, unsigned width, unsigned operation,
                   const Trees &args)
        {
                FoamOp     selector;
                FoamOpInfo info{};
                if (!foamOpEncode(family, width, 0, operation, selector) ||
                    !foamOpInfo(selector, info))
                        throw Refusal{};
                Foam call = foamNewEmpty(FOAM_BCall, args.size() + 1);
                call->foamBCall.op = selector;
                for (unsigned i = 0; i < args.size(); ++i)
                        call->foamBCall.argv[i] = args[i];
                return call;
        }
        Foam
        constant(unsigned width, std::uint64_t n)
        {
                return aldor::scalar::materialize(
                        {FoamTag(FOAM_Bits1 + width), {n, 0}}, target);
        }
        int
        pairFormat(FoamTag second)
        {
                for (int i = 0; i < fboxSize(extraFormats); ++i) {
                        Foam format = fboxNth(extraFormats, i);
                        if (foamTag(format) == FOAM_DDecl &&
                            format->foamDDecl.usage == FOAM_DDecl_Multi &&
                            foamDDeclArgc(format) == 2 &&
                            format->foamDDecl.argv[0]->foamDecl.type ==
                                    FOAM_Bits64 &&
                            format->foamDDecl.argv[1]->foamDecl.type == second)
                                return i;
                }
                Foam format = foamNewEmpty(FOAM_DDecl, 3);
                format->foamDDecl.usage = FOAM_DDecl_Multi;
                format->foamDDecl.argv[0] = foamNewDecl(
                        FOAM_Bits64, strCopy("low"), emptyFormatSlot);
                format->foamDDecl.argv[1] =
                        foamNewDecl(second, strCopy("high"), emptyFormatSlot);
                return fboxAdd(extraFormats, format);
        }
        void
        pair(Foam low, Foam high, int format, Foam call, bool product = false)
        {
                Foam lhs = foamNewEmpty(FOAM_Values, 2);
                lhs->foamValues.argv[0] = low;
                lhs->foamValues.argv[1] = high;
                addNode(foamNewSet(lhs, foamNewMFmt(format, call)), false,
                        false, product);
        }
        bool
        exposeProduct(Foam destination, Foam rhs)
        {
                Foam call =
                        foamTag(rhs) == FOAM_MFmt ? rhs->foamMFmt.value : rhs;
                if (foamTag(call) != FOAM_BCall ||
                    foamOpFamily(call->foamBCall.op) != 7 ||
                    foamOpOperation(call->foamBCall.op) != 3 ||
                    foamOpWidth(call->foamBCall.op) != 6 ||
                    foamOpMode(call->foamBCall.op) != 0 ||
                    foamTag(destination) != FOAM_Values ||
                    foamArgc(destination) != 2)
                        return false;
                // Preserve the authoritative full-word builtin when native
                // composition is requested. GenC uses its shared product and
                // accumulation fragments to stage independent products; it
                // must not recover that operation from a second decomposition.
                if (optIsNativeChainWanted())
                        return false;
                Foam pl = foamNewLoc(temporary(FOAM_Bits64)),
                     ph = foamNewLoc(temporary(FOAM_Bits64));
                pair(pl, ph, pairFormat(FOAM_Bits64),
                     scalarCall(7, 6, 2,
                                {call->foamBCall.argv[2],
                                 call->foamBCall.argv[3]}),
                     true);
                Foam                    low = pl, carryA = nullptr;
                aldor::scalar::Constant addend;
                bool zero = aldor::scalar::readConstant(call->foamBCall.argv[1],
                                                        addend, target) ==
                                    aldor::scalar::Refusal::None &&
                            !addend.bits.lo && !addend.bits.hi;
                if (!zero) {
                        low = foamNewLoc(temporary(FOAM_Bits64));
                        carryA = foamNewLoc(temporary(FOAM_Bits1));
                        pair(low, carryA, pairFormat(FOAM_Bits1),
                             scalarCall(1, 6, 37,
                                        {constant(0, 0), foamCopy(pl),
                                         call->foamBCall.argv[1]}));
                }
                Foam carryB = foamNewLoc(temporary(FOAM_Bits1));
                pair(foamCopy(destination->foamValues.argv[0]), carryB,
                     pairFormat(FOAM_Bits1),
                     scalarCall(1, 6, 37,
                                {constant(0, 0), foamCopy(low),
                                 call->foamBCall.argv[0]}));
                Foam carries = scalarCall(8, 6, 10, {foamCopy(carryB)});
                if (carryA)
                        carries = scalarCall(
                                3, 6, 0,
                                {scalarCall(8, 6, 10, {foamCopy(carryA)}),
                                 carries});
                addNode(foamNewSet(
                        foamCopy(destination->foamValues.argv[1]),
                        scalarCall(3, 6, 0, {foamCopy(ph), carries})));
                return true;
        }
        void
        statement(Foam statement)
        {
                if (foamTag(statement) == FOAM_NOp) {
                        ++order;
                        return;
                }
                if (foamTag(statement) != FOAM_Set)
                        throw Refusal{};
                Foam lhs = statement->foamSet.lhs,
                     rhs = value(statement->foamSet.rhs);
                if (foamTag(lhs) == FOAM_TRElt) {
                        Foam destination = foamCopyNode(lhs);
                        destination->foamTRElt.expr =
                                value(lhs->foamTRElt.expr);
                        destination->foamTRElt.index =
                                value(lhs->foamTRElt.index);
                        memory(destination, lhs, true);
                        addNode(foamNewSet(destination, rhs), false, true);
                }
                else {
                        Trees old, newValues;
                        if (foamTag(lhs) == FOAM_Loc)
                                old.push_back(lhs);
                        else if (foamTag(lhs) == FOAM_Values) {
                                for (int i = 0; i < foamArgc(lhs); ++i)
                                        old.push_back(lhs->foamValues.argv[i]);
                        }
                        else
                                throw Refusal{};
                        for (Foam variable : old) {
                                if (foamTag(variable) != FOAM_Loc ||
                                    !scalar(type(variable)))
                                        throw Refusal{};
                                int localIndex = temporary(type(variable));
                                newValues.push_back(foamNewLoc(localIndex));
                        }
                        Foam destination =
                                newValues.size() == 1
                                        ? newValues[0]
                                        : foamNewEmpty(FOAM_Values,
                                                       newValues.size());
                        if (newValues.size() > 1)
                                for (unsigned i = 0; i < newValues.size(); ++i)
                                        destination->foamValues.argv[i] =
                                                newValues[i];
                        if (!exposeProduct(destination, rhs))
                                addNode(foamNewSet(destination, rhs));
                        for (unsigned i = 0; i < old.size(); ++i)
                                current[old[i]->foamLoc.index] = newValues[i];
                }
                ++order;
        }

        // Follow only representation identities and private SSA copies. Pair
        // outputs are stopping points: replacing either with the entire pair
        // would lose which result is being observed.
        Foam
        copiedValue(Foam f, const std::set<int> &stops,
                    unsigned depth = 0) const
        {
                if (depth > 128)
                        throw Refusal{};
                f = strip(f);
                if (foamTag(f) == FOAM_Loc && !stops.count(f->foamLoc.index)) {
                        auto it = definitions.find(f->foamLoc.index);
                        if (it != definitions.end())
                                return copiedValue(it->second, stops,
                                                   depth + 1);
                }
                return f;
        }
        bool
        scalarElement(Foam f, FoamTag payload) const
        {
                if (foamTag(f) != FOAM_TRElt || f->foamTRElt.field != 0)
                        return false;
                Foam fmt = formats->foamDFmt.argv[f->foamTRElt.format];
                if (fmt->foamDDecl.usage != FOAM_DDecl_TrailingArray ||
                    foamTRDDeclTDeclN(fmt) != 1)
                        return false;
                FoamTag t = FoamTag(foamTRDDeclTDecl(fmt, 0)->foamDecl.type);
                return t == payload ||
                       (t == FOAM_Word &&
                        target.wordWidth == foamFixedBitWidth(payload));
        }
        bool
        sameLane(Foam access, Foam first, unsigned lane, FoamTag payload) const
        {
                if (!scalarElement(access, payload) ||
                    !scalarElement(first, payload) ||
                    access->foamTRElt.format != first->foamTRElt.format ||
                    !foamEqual(access->foamTRElt.expr, first->foamTRElt.expr))
                        return false;
                Index a = affine(access->foamTRElt.index),
                      b = affine(first->foamTRElt.index);
                return sameTerms(a.terms, b.terms) &&
                       a.offset - b.offset == lane;
        }

        /* Recognize a native realization of the WHOLE counted prefix.
         *
         *   load a[i],b[i]; (r[i],c)=AddCarry(c,a[i],b[i]); i++
         *
         * The unroller supplies the nonoverflowing distance proof and the
         * scheduler already proves pointwise independence over the full prefix.
         * Here we require one chain, matching contiguous scalar fields, and only
         * induction/carry live-outs. Thus dead pure address/copy nodes may vanish;
         * no other observable intermediate definition or memory effect is lost.
         * Exact aliases remain legal: read each pair before its matching stores;
         * shifted overlaps keep the original guarded fallback. The carried input
         * MUST be the same ordinary local receiving the last state: a chain that
         * resets its carry each block is not a loop-carried chain.
         *
         * This describes ordinary FOAM memory/arithmetic/control, not native
         * instructions. GenC derives physical addresses and chooses a target
         * realization from the same builtin fragments. Legality is independent
         * of that choice; initial profitability is opt-in and bounded by the
         * existing unroller. Multiple chains, other live-outs, computed operands
         * and multi-field layouts deliberately retain ordinary scheduling.
         *
         * A MulAdd recurrence is also admitted, with one invariant multiplier,
         * one contiguous multiplicand and either zero or a contiguous addend.
         * Its full-word state is NOT a bit.
         * The backend may retain (previous product high, overflow flag) together:
         * low(p_i)+high(p_{i-1})+flag gives exactly the original recurrence. The
         * product high is at most B-2, so high+flag cannot overflow at final
         * materialization. This alternate native state exists only inside the
         * one composed statement; ordinary FOAM/ABI/AO state remains full width.
         */
        void
        chainLoop(ScheduledRegion &out) const
        {
                // The current native address fragments use AArch64 X registers;
                // wider/narrower pointer ABIs retain ordinary C realization.
                if (target.pointerWidth != 64 || target.wordWidth != 64)
                        return;
                if (type(region.induction) != FOAM_Word &&
                    type(region.induction) != FOAM_Bits64)
                        return;
                StoRootVector<FoamChainOperation> operations;
                std::set<int>                     lows, states;
                FoamChainNative                   kind = FoamChainNative::None;
                FoamTag                           payload = FOAM_NOp;
                for (const Node &node : nodes) {
                        FoamChainOperation op;
                        if (!FoamChainUseDef::operation(node.statement, op))
                                continue;
                        FoamOpInfo info{};
                        foamOpInfo(op.call->foamBCall.op, info);
                        FoamChainShape shape;
                        if (!foamChainShape(info, shape))
                                continue;
                        FoamTag operand = shape.payload;
                        if (!operations.empty() &&
                            (kind != info.orthogonal->chain.native ||
                             payload != operand))
                                return;
                        payload = operand;
                        kind = info.orthogonal->chain.native;
                        operations.push_back(op);
                        lows.insert(
                                op.outputs->foamValues.argv[0]->foamLoc.index);
                        states.insert(op.state()->foamLoc.index);
                }
                if (operations.size() != region.factor ||
                    states.size() != region.factor ||
                    lows.size() != region.factor)
                        return;
                bool product = kind == FoamChainNative::MulAdd;
                Foam a = nullptr, b = nullptr, destination = nullptr,
                     multiplier = nullptr;
                const std::set<int> empty;
                for (unsigned i = 0; i < operations.size(); ++i) {
                        const auto &op = operations[i];
                        if (i && !foamEqual(copiedValue(op.input(), states),
                                            operations[i - 1].state()))
                                return;
                        Foam x = expand(copiedValue(
                                op.call->foamBCall.argv[product ? 3 : 1],
                                empty));
                        Foam y = expand(
                                copiedValue(op.call->foamBCall.argv[2], empty));
                        x = strip(x);
                        y = strip(y);
                        if (product) {
                                // p=x*d, with one full-word incoming state and a
                                // A zero addend permits the continuous high+flag
                                // recurrence. A contiguous nonzero addend instead
                                // permits a block product followed by block addition.
                                // GenC selects the schedule; both have the SAME
                                // full-word MulAdd semantics and alias proof.
                                aldor::scalar::Constant zero;
                                Foam addend = expand(copiedValue(
                                        op.call->foamBCall.argv[1], empty));
                                bool isZero =
                                        aldor::scalar::readConstant(addend,
                                                                    zero) ==
                                                aldor::scalar::Refusal::None &&
                                        !zero.bits.lo && !zero.bits.hi;
                                if (!i && !isZero)
                                        b = strip(addend);
                                if (isZero ? b != nullptr
                                           : (!b || !sameLane(strip(addend), b,
                                                              i, payload)))
                                        return;
                                if (foamTag(x) != FOAM_TRElt)
                                        std::swap(x, y);
                                if (!invariantAddress(y))
                                        return;
                                if (!i) {
                                        a = x;
                                        multiplier = y;
                                }
                                if (!sameLane(x, a, i, payload) ||
                                    !foamEqual(y, multiplier))
                                        return;
                        }
                        else {
                                if (!i) {
                                        a = x;
                                        b = y;
                                }
                                if (!sameLane(x, a, i, payload) ||
                                    !sameLane(y, b, i, payload))
                                        return;
                        }
                }
                std::set<unsigned> written;
                for (const Node &node : nodes)
                        if (node.store) {
                                Foam     s = node.statement,
                                         value = copiedValue(s->foamSet.rhs, lows);
                                unsigned lane = operations.size();
                                for (unsigned i = 0; i < operations.size(); ++i)
                                        if (foamEqual(
                                                    value,
                                                    operations[i]
                                                            .outputs->foamValues
                                                            .argv[0]))
                                                lane = i;
                                if (lane == operations.size() ||
                                    !written.insert(lane).second)
                                        return;
                                Foam access = expand(s->foamSet.lhs);
                                if (!lane)
                                        destination = access;
                        }
                if (!destination || written.size() != region.factor)
                        return;
                for (const Node &node : nodes)
                        if (node.store) {
                                Foam value = copiedValue(
                                        node.statement->foamSet.rhs, lows);
                                for (unsigned i = 0; i < operations.size(); ++i)
                                        if (foamEqual(
                                                    value,
                                                    operations[i]
                                                            .outputs->foamValues
                                                            .argv[0]) &&
                                            !sameLane(expand(node.statement
                                                                     ->foamSet
                                                                     .lhs),
                                                      destination, i, payload))
                                                return;
                        }
                Foam carry = nullptr;
                bool sawInduction = false;
                for (const auto &[variable, last] : current) {
                        if (!useDef.liveOutsideSuffix(
                                    lastDefinitions.at(variable), variable,
                                    region.body->code,
                                    lastPositions.at(variable)))
                                continue;
                        if (variable == region.induction->foamLoc.index) {
                                sawInduction = true;
                                continue;
                        }
                        if (carry ||
                            !foamEqual(copiedValue(last, states),
                                       operations.back().state()) ||
                            type(foamNewLoc(variable)) !=
                                    (product ? FOAM_Bits64 : FOAM_Bits1))
                                return;
                        carry = foamNewLoc(variable);
                }
                if (!sawInduction || !carry ||
                    !foamEqual(copiedValue(operations.front().input(), states),
                               carry))
                        return;
                out.loop.a = a;
                out.loop.b = b;
                out.loop.destination = destination;
                out.loop.induction = foamCopy(region.induction);
                out.loop.carry = carry;
                out.loop.multiplier = multiplier;
                out.loop.native = kind;
                out.loop.payload = payload;
        }

      public:
        Block(Foam p, Foam *fmt, const aldor::scalar::Target &t,
              const UnrolledRegion &r, const FoamChainUseDef &proof)
            : program(p), formats(*fmt), unitFormats(fmt),
              locals(fboxNew(p->foamProg.locals)), extraFormats(fboxNew(*fmt)),
              target(t), useDef(proof), region(r),
              originalLocals(foamDDeclArgc(p->foamProg.locals))
        {
                for (int i = 0; i < foamArgc(region.body->code) - 1; ++i) {
                        Foam s = region.body->code->foamSeq.argv[i];
                        if (foamTag(s) == FOAM_Set) {
                                std::set<int> written;
                                localWrites(s->foamSet.lhs, written);
                                for (int variable : written) {
                                        modified.insert(variable);
                                        lastDefinitions[variable] = s;
                                        lastPositions[variable] = i;
                                }
                        }
                }
        }
        ~Block()
        {
                if (locals)
                        fboxFree(locals);
                if (extraFormats)
                        fboxFree(extraFormats);
        }
        bool
        build(ScheduledRegion &out, bool loopChains)
        {
                try {
                        // Address envelopes prove monotone native-sized index
                        // streams, not modular subword streams. A 32-bit index
                        // can wrap within a valid large 64-bit allocation; until
                        // an explicit no-wrap proof exists, leave it unchanged.
                        if (foamTag(region.induction) != FOAM_Loc ||
                            (1u << region.widthCode) != target.pointerWidth ||
                            target.wordWidth != target.pointerWidth)
                                return false;
                        Trees original;
                        Foam  first = nullptr;
                        for (int i = 0; i < foamArgc(region.body->code) - 1;
                             ++i) {
                                Foam s = region.body->code->foamSeq.argv[i];
                                // Anchor a mathematical statement, rather than
                                // a removable leading no-op, and scope the plan
                                // by its defining program through C-only copies.
                                if (!first && foamTag(s) == FOAM_NOp)
                                        continue;
                                if (!first)
                                        first = s;
                                original.push_back(foamCopy(s));
                                statement(s);
                        }
                        if (stores < 2)
                                return false;
                        Stream *destination = nullptr;
                        for (auto &s : streams)
                                for (const auto &use : s.uses)
                                        if (use.write) {
                                                if (destination &&
                                                    destination != &s)
                                                        return false;
                                                destination = &s;
                                        }
                        if (!destination)
                                return false;
                        std::set<std::uint64_t> written;
                        for (const auto &use : destination->uses)
                                if (use.write)
                                        written.insert(use.offset);
                        if (written.size() != region.factor)
                                return false;
                        for (auto &source : streams) {
                                bool read = false,
                                     allowExact = !source.metadata &&
                                                  !source.broadcast;
                                for (const auto &use : source.uses)
                                        if (!use.write) {
                                                read = true;
                                                for (const auto &store :
                                                     destination->uses)
                                                        if (store.write &&
                                                            store.order <
                                                                    use.order &&
                                                            store.offset ==
                                                                    use.offset)
                                                                allowExact =
                                                                        false;
                                        }
                                if (!read)
                                        continue;
                                if (source.owner && destination->owner &&
                                    source.owner != destination->owner)
                                        continue;
                                if (foamEqual(source.first,
                                              destination->first)) {
                                        if (!allowExact)
                                                return false;
                                        continue;
                                }
                                out.guards.push_back(
                                        {destination->first, source.first,
                                         source.metadata || source.broadcast,
                                         allowExact});
                        }
                        // Address prerequisites receive the same priority as
                        // loads. Recursively close over SSA definitions; do not
                        // pull dependent carry arithmetic across a real edge.
                        std::map<int, unsigned> producer;
                        for (unsigned i = 0; i < nodes.size(); ++i)
                                for (int variable : nodes[i].writes)
                                        producer[variable] = i;
                        std::set<unsigned>       address;
                        std::function<void(int)> need = [&](int variable) {
                                auto p = producer.find(variable);
                                if (p == producer.end() ||
                                    !address.insert(p->second).second)
                                        return;
                                for (int input : nodes[p->second].reads)
                                        need(input);
                        };
                        for (const auto &n : nodes)
                                if (n.load)
                                        for (int variable : n.reads)
                                                need(variable);
                        for (unsigned i : address)
                                nodes[i].address = true;
                        Trees         ordered;
                        std::set<int> available;
                        for (unsigned i = 0; i < originalLocals; ++i)
                                available.insert(i);
                        available.insert(invariantLocals.begin(),
                                         invariantLocals.end());
                        std::vector<bool> done(nodes.size());
                        for (unsigned n = 0; n < nodes.size(); ++n) {
                                int best = -1, rank = 99;
                                for (unsigned i = 0; i < nodes.size(); ++i)
                                        if (!done[i]) {
                                                bool ready = true;
                                                for (int variable :
                                                     nodes[i].reads)
                                                        if (!available.count(
                                                                    variable))
                                                                ready = false;
                                                if (nodes[i].store)
                                                        for (unsigned j = 0;
                                                             j < i; ++j)
                                                                if (nodes[j].store &&
                                                                    !done[j])
                                                                        ready = false;
                                                int priority =
                                                        nodes[i].address ||
                                                                        nodes[i].load
                                                                ? 0
                                                        : nodes[i].product ? 1
                                                        : nodes[i].store   ? 3
                                                                           : 2;
                                                if (ready && priority < rank) {
                                                        best = i;
                                                        rank = priority;
                                                }
                                        }
                                if (best < 0)
                                        throw Refusal{};
                                done[best] = true;
                                ordered.push_back(nodes[best].statement);
                                available.insert(nodes[best].writes.begin(),
                                                 nodes[best].writes.end());
                        }
                        // Only observable final definitions need copy-out.
                        // The original reaching definitions include back-edge
                        // reads, so loop-carried state is preserved. Copying all
                        // dead source temporaries made otherwise single-use
                        // carry links appear to have additional consumers.
                        for (const auto &[variable, last] : current)
                                if (useDef.liveOutsideSuffix(
                                            lastDefinitions.at(variable),
                                            variable, region.body->code,
                                            lastPositions.at(variable)))
                                        ordered.push_back(
                                                foamNewSet(foamNewLoc(variable),
                                                           foamCopy(last)));
                        if (loopChains)
                                chainLoop(out);
                        out.program = program;
                        out.first = first;
                        out.original = sequence(original);
                        out.ordered = sequence(ordered);
                        out.invariants = sequence(invariants);
                        out.remaining = foamCopy(region.remaining);
                        out.factor = region.factor;
                        if (!out.guards.empty() || !invariants.empty()) {
                                out.initialized = temporary(FOAM_Bool);
                                out.safe = temporary(FOAM_Bool);
                        }
                        program->foamProg.locals = finish(locals);
                        locals = nullptr;
                        *unitFormats = finish(extraFormats);
                        extraFormats = nullptr;
                        return true;
                }
                catch (const Refusal &) {
                        return false;
                }
        }
};
}

void
scheduleNativeUnit(Foam unit, const aldor::scalar::Target &target,
                   bool coalesce, NativeSchedules &plans, bool chains,
                   bool loopChains)
{
        if (chains)
                chainStripUnit(unit);
        Foam defs = unit->foamUnit.defs;
        for (int i = 0; i < foamArgc(defs); ++i) {
                Foam program = defs->foamDDef.argv[i]->foamDef.rhs;
                if (foamTag(program) != FOAM_Prog ||
                    !(program->foamProg.infoBits & IB_LOOP_EXPANDED) ||
                    !ofUseDefSupported(program->foamProg.body))
                        continue;
                FlowGraph graph = flogFrProg(program, FLOG_UniqueExit);
                if (!usedefChainsFrFlog(graph, UD_OUTPUT_UdList)) {
                        flogToProg(graph);
                        continue;
                }
                Dominators dominators;
                LoopList   loops = lpNaturalLoopsFrFlog(graph, &dominators);
                struct Entry {
                        UnrolledRegion  control;
                        ScheduledRegion plan;
                };
                StoRootVector<Entry> selected;
                FoamChainUseDef proof(graph, unit->foamUnit.formats, target);
                listIter(Loop, loop, loops, {
                        UnrolledRegion control;
                        if (unrollRegion(loop, unit->foamUnit.formats, target,
                                         control)) {
                                ScheduledRegion plan;
                                Block block(program, &unit->foamUnit.formats,
                                            target, control, proof);
                                if (block.build(plan, loopChains && chains &&
                                                              !coalesce))
                                        selected.push_back(
                                                {control, std::move(plan)});
                        }
                });
                usedefChainsFreeFrFlog(graph);
                listIter(Loop, loop, loops, lpLoopFree(loop));
                listFree(Loop)(loops);
                lpDominatorsFree(dominators);
                for (auto &entry : selected) {
                        auto &plan = entry.plan;
                        if (coalesce) {
                                // The live graph owns the old body's labels:
                                // flogFrProg has consumed them. Copy the header
                                // and local declarations, never that stale Seq.
                                Foam branch = foamCopyNode(program);
                                branch->foamProg.locals =
                                        foamCopy(program->foamProg.locals);
                                branch->foamProg.nLabels = 0;
                                Trees statements;
                                for (int j = 0; j < foamArgc(plan.ordered); ++j)
                                        statements.push_back(
                                                plan.ordered->foamSeq.argv[j]);
                                statements.push_back(
                                        foamNewReturn(foamNew(FOAM_Values, 0)));
                                branch->foamProg.body = sequence(statements);
                                branch->foamProg.retType = FOAM_NOp;
                                branch->foamProg.format = emptyFormatSlot;
                                foamOptInfo(branch) = inlInfoNew(
                                        nullptr, branch, nullptr, false);
                                coalesceProg(branch, &unit->foamUnit.formats,
                                             target);
                                program->foamProg.locals =
                                        branch->foamProg.locals;
                                Trees result;
                                for (int j = 0;
                                     j < foamArgc(branch->foamProg.body); ++j) {
                                        Foam s = branch->foamProg.body->foamSeq
                                                         .argv[j];
                                        if (foamTag(s) != FOAM_Return &&
                                            foamTag(s) != FOAM_Label)
                                                result.push_back(s);
                                }
                                plan.ordered = sequence(result);
                        }
                        if (plan.initialized >= 0) {
                                int    label = flogReserveLabel(graph);
                                BBlock reset = bbNew(
                                        sequence(
                                                {foamNewSet(
                                                         foamNewLoc(
                                                                 plan.initialized),
                                                         foamNewBool(false)),
                                                 foamNewGoto(
                                                         entry.control.header
                                                                 ->label)}),
                                        label);
                                flogSetBlock(graph, label, reset);
                                bbufAdd1(reset->exits, entry.control.header);
                                flogIter(graph, pred, {
                                        if (pred == entry.control.body ||
                                            pred == entry.control.distance ||
                                            pred == entry.control.header ||
                                            pred == reset)
                                                continue;
                                        for (int edge = 0; edge < bbExitC(pred);
                                             ++edge)
                                                if (bbExit(pred, edge) ==
                                                    entry.control.header)
                                                        bbSetExit(pred, edge,
                                                                  reset);
                                });
                                if (graph->block0 == entry.control.header) {
                                        graph->block0->isblock0 = false;
                                        reset->isblock0 = true;
                                        graph->block0 = reset;
                                }
                        }
                        plans.regions.push_back(std::move(plan));
                }
                flogToProg(graph);
        }
        if (chains) {
                // Rebuild the ordinary Seq before reading it. Its IDs and all
                // private alternatives share one advancing procedure namespace;
                // no later pass may restart an alternative's counter at one.
                chainUnit(unit, target);
                using Namespaces = std::map<
                        Foam, unsigned, FoamChainNodeLess,
                        StoRootAllocator<std::pair<const Foam, unsigned>>>;
                Namespaces next;
                for (auto &plan : plans.regions) {
                        auto entry = next.emplace(plan.program, 0);
                        if (entry.second)
                                entry.first->second = chainNextId(
                                        plan.program->foamProg.body);
                        chainSequence(plan.program, unit->foamUnit.formats,
                                      &plan.ordered, target,
                                      entry.first->second);
                        chainSequence(plan.program, unit->foamUnit.formats,
                                      &plan.original, target,
                                      entry.first->second);
                }
        }
}
