/*****************************************************************************
 *
 * of_value.h: Immutable-by-use aggregate promotion. Private implementation
 * of of_emerg.cpp.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Immutable-by-use aggregate promotion. Private implementation of of_emerg.cpp.
// Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#ifndef ALDOR_OF_VALUE_H
#define ALDOR_OF_VALUE_H
#include <algorithm>
#include <cstdint>
#include <functional>
#include <map>
#include <vector>

namespace {
struct VpPair {
        AInt    box, unbox;
        FoamTag payload;
};
static const VpPair vpPairs[] = {
#define VP_PAIR(n, t) {FOAM_BVal_Box##n, FOAM_BVal_Unbox##n, FOAM_##t}
        VP_PAIR(Bits32, Bits32), VP_PAIR(Int32, Bits32),
        VP_PAIR(Flo32, SFlo),    VP_PAIR(Bits64, Bits64),
        VP_PAIR(Int64, Bits64),  VP_PAIR(Nat64, Bits64),
        VP_PAIR(Flo64, DFlo),    VP_PAIR(Bits128, Bits128),
        VP_PAIR(Rec, Rec),       VP_PAIR(Arr, Arr),
        VP_PAIR(Het, RRec),      VP_PAIR(Gar, TR),

#undef VP_PAIR
};
static bool
vpReference(FoamTag t)
{
        return t == FOAM_Rec || t == FOAM_Arr || t == FOAM_RRec || t == FOAM_TR;
}
static const VpPair *
vpPair(AInt op, bool box)
{
        for (const auto &p : vpPairs)
                if ((box ? p.box : p.unbox) == op)
                        return &p;
        return nullptr;
}
// Only identity carrier casts are transparent to container alias analysis.
static Foam
vpView(Foam f)
{
        for (;;) {
                f = foamSkipNonAssoc(f);
                if (foamTag(f) != FOAM_Cast)
                        return f;
                auto t = FoamTag(f->foamCast.type);
                if (t != FOAM_Word && !vpReference(t))
                        return f;
                f = f->foamCast.expr;
        }
}
static int
vpLoc(Foam f)
{
        f = vpView(f);
        return foamTag(f) == FOAM_Loc ? int(f->foamLoc.index) : -1;
}
// Analysis-only view. The calls may be erased only after the whole copy
// component proves fresh, initialized, compatible storage. An opaque reference
// can fail alignment, ownership or representability checks despite matching tags.
static Foam
vpReferencePair(Foam f, FoamTag carrier = FOAM_LIMIT)
{
        if (foamTag(f) != FOAM_BCall || foamBCallArgc(f) != 1)
                return nullptr;
        const auto *p = vpPair(f->foamBCall.op, false);
        Foam        b = f->foamBCall.argv[0];
        if (!p || !vpReference(p->payload) ||
            (carrier != FOAM_LIMIT && carrier != p->payload) ||
            foamTag(b) != FOAM_BCall || foamBCallArgc(b) != 1 ||
            b->foamBCall.op != p->box)
                return nullptr;
        return b->foamBCall.argv[0];
}
static int
vpCopyLoc(Foam f)
{
        f = vpView(f);
        if (Foam source = vpReferencePair(f))
                f = vpView(source);
        if (foamTag(f) == FOAM_BCall && foamBCallArgc(f) == 1) {
                auto p = vpPair(f->foamBCall.op, true);
                if (!p)
                        p = vpPair(f->foamBCall.op, false);
                if (p && vpReference(p->payload))
                        f = vpView(f->foamBCall.argv[0]);
        }
        return foamTag(f) == FOAM_Loc ? int(f->foamLoc.index) : -1;
}
static bool
vpIndex(Foam f, int &n)
{
        f = foamSkipNonAssoc(f);
        if (foamTag(f) == FOAM_SInt && f->foamSInt.SIntData >= 0 &&
            f->foamSInt.SIntData <= 32) {
                n = int(f->foamSInt.SIntData);
                return true;
        }
        unsigned v;
        if (!aldor::scalar::selectIndex(f, 33, v))
                return false;
        n = int(v);
        return true;
}
static FoamTag
vpType(Foam f, Foam prog, Foam formats)
{
        return foamExprType(f, prog, formats, nullptr, nullptr, nullptr);
}
// Total scalar Unbox(Box(x)) pairs are independent of alias analysis.
// References require the proven fresh component below. Never perform the
// reverse rewrite: Box(Unbox(x)) can validate a tag and can allocate a new cell.
static Foam
vpCancel(Foam f, Foam prog, Foam formats, bool &changed)
{
        foamIter(f, a, *a = vpCancel(*a, prog, formats, changed));
        if (foamTag(f) == FOAM_BCall && foamBCallArgc(f) == 1) {
                Foam b = f->foamBCall.argv[0];
                if (foamTag(b) == FOAM_BCall && foamBCallArgc(b) == 1) {
                        for (const auto &p : vpPairs)
                                if (!vpReference(p.payload) &&
                                    f->foamBCall.op == p.unbox &&
                                    b->foamBCall.op == p.box) {
                                        Foam value =
                                                foamCopy(b->foamBCall.argv[0]);
                                        foamFree(f);
                                        changed = true;
                                        return value;
                                }
                }
        }
        if (foamTag(f) == FOAM_Cast &&
            (f->foamCast.type == FOAM_DFlo || f->foamCast.type == FOAM_SFlo)) {
                Foam b = f->foamCast.expr;
                if (foamTag(b) == FOAM_Cast && b->foamCast.type == FOAM_Word &&
                    vpType(b->foamCast.expr, prog, formats) ==
                            f->foamCast.type) {
                        Foam value = foamCopy(b->foamCast.expr);
                        foamFree(f);
                        changed = true;
                        return value;
                }
        }
        return f;
}
struct VpShape {
        enum Kind {
                None,
                Rec,
                Arr,
                Het,
                Gar,
                ScalarBox,
                LegacyBox
        } kind = None;
        int                  format = -1, extent = 0, header = 0, tail = 0;
        const VpPair        *pair = nullptr;
        Foam                 allocation = nullptr;
        std::vector<FoamTag> types;
        std::vector<int>     fieldFormats;
        bool
        same(const VpShape &s) const
        {
                return kind == s.kind && format == s.format &&
                       extent == s.extent && header == s.header &&
                       tail == s.tail && pair == s.pair && types == s.types &&
                       (kind != Het || foamEqual(allocation->foamRRNew.fmt,
                                                 s.allocation->foamRRNew.fmt));
        }
        FoamTag
        carrier() const
        {
                return kind == Rec         ? FOAM_Rec
                       : kind == Arr       ? FOAM_Arr
                       : kind == Het       ? FOAM_RRec
                       : kind == Gar       ? FOAM_TR
                       : kind == ScalarBox ? FOAM_Box
                                           : FOAM_Word;
        }
};
class ValuePromotion {
        Foam                          prog, formats, locals, body;
        int                           count, n;
        std::vector<int>              parent, definitions;
        StoRootVector<Foam>           unique;
        std::vector<std::vector<int>> next, previous;
        std::vector<bool>             reachable;
        StoRootVector<Foam>           newDecls;
        int
        root(int x)
        {
                return parent[x] == x ? x : parent[x] = root(parent[x]);
        }
        void
        join(int a, int b)
        {
                if (a >= 0 && b >= 0)
                        parent[root(a)] = root(b);
        }
        bool
        assign(Foam s) const
        {
                return foamTag(s) == FOAM_Set || foamTag(s) == FOAM_Def;
        }
        Foam
        resolve(Foam f)
        {
                f = vpView(f);
                int l = vpLoc(f);
                if (l >= 0 && l < count && definitions[l] == 1 && unique[l])
                        return vpView(unique[l]);
                return f;
        }
        FoamTag
        rawFieldType(Foam size, Foam format, int index, int owner)
        {
                int bytes;
                if (owner < 0 || !vpIndex(size, bytes))
                        return FOAM_LIMIT;
                FoamTag result = FOAM_LIMIT;
                bool    bad = false;
                // Byte extents alone do not identify a type. All typed accesses
                // in this copy component must agree, and have exactly that size.
                std::function<void(Foam)> inspect = [&](Foam f) {
                        if (foamTag(f) == FOAM_AElt) {
                                int  zero;
                                Foam address = vpView(f->foamAElt.expr);
                                if (vpIndex(f->foamAElt.index, zero) &&
                                    zero == 0 &&
                                    foamTag(address) == FOAM_RRElt &&
                                    address->foamRRElt.field == index &&
                                    foamEqual(resolve(address->foamRRElt.fmt),
                                              format)) {
                                        int l = vpCopyLoc(
                                                address->foamRRElt.data);
                                        if (l >= 0 && l < count &&
                                            root(l) == root(owner)) {
                                                FoamTag type = FoamTag(
                                                        f->foamAElt.baseType);
                                                auto target = optScalarTarget();
                                                unsigned width =
                                                        foamRepresentationWidth(
                                                                type, target);
                                                int extent =
                                                        width ? int((width +
                                                                     BYTE_BITS -
                                                                     1) /
                                                                    BYTE_BITS)
                                                              : 0;
                                                if (!extent ||
                                                    extent != bytes ||
                                                    (result != FOAM_LIMIT &&
                                                     result != type))
                                                        bad = true;
                                                result = type;
                                        }
                                }
                        }
                        foamIter(f, a, inspect(*a));
                };
                inspect(body);
                return bad ? FOAM_LIMIT : result;
        }
        bool
        shape(Foam f, VpShape &s, int owner)
        {
                // Floating carrier boxes are casts, not RNew or modern tagged Box builtins.
                Foam original = foamSkipNonAssoc(f);
                if (foamTag(original) == FOAM_Cast &&
                    original->foamCast.type == FOAM_Word) {
                        auto t = vpType(original->foamCast.expr, prog, formats);
                        if (t == FOAM_DFlo || t == FOAM_SFlo) {
                                s.kind = VpShape::LegacyBox;
                                s.types = {t};
                                s.allocation = original;
                                return true;
                        }
                }
                f = vpView(f);
                s.allocation = f;
                if (foamTag(f) == FOAM_RNew) {
                        s.kind = VpShape::Rec;
                        s.format = int(f->foamRNew.format);
                        Foam d = formats->foamDFmt.argv[s.format];
                        for (int i = 0; i < foamDDeclArgc(d); ++i) {
                                s.types.push_back(FoamTag(
                                        d->foamDDecl.argv[i]->foamDecl.type));
                                s.fieldFormats.push_back(int(
                                        d->foamDDecl.argv[i]->foamDecl.format));
                        }
                }
                else if (foamTag(f) == FOAM_ANew) {
                        if (!vpIndex(f->foamANew.size, s.extent))
                                return false;
                        s.kind = VpShape::Arr;
                        s.types.assign(s.extent, FoamTag(f->foamANew.eltType));
                }
                else if (foamTag(f) == FOAM_TRNew) {
                        if (!vpIndex(f->foamTRNew.size, s.extent))
                                return false;
                        s.kind = VpShape::Gar;
                        s.format = int(f->foamTRNew.format);
                        Foam d = formats->foamDFmt.argv[s.format];
                        if (d->foamDDecl.usage != FOAM_DDecl_TrailingArray)
                                return false;
                        s.header = foamTRDDeclIDeclN(d);
                        s.tail = foamTRDDeclTDeclN(d);
                        for (int i = 0; i < s.header; ++i) {
                                s.types.push_back(FoamTag(
                                        foamTRDDeclIDecl(d, i)->foamDecl.type));
                                s.fieldFormats.push_back(
                                        int(foamTRDDeclIDecl(d, i)
                                                    ->foamDecl.format));
                        }
                        for (int i = 0; i < s.extent; ++i)
                                for (int j = 0; j < s.tail; ++j) {
                                        s.types.push_back(FoamTag(
                                                foamTRDDeclTDecl(d, j)
                                                        ->foamDecl.type));
                                        s.fieldFormats.push_back(
                                                int(foamTRDDeclTDecl(d, j)
                                                            ->foamDecl.format));
                                }
                }
                else if (foamTag(f) == FOAM_RRNew) {
                        Foam fmt = resolve(f->foamRRNew.fmt);
                        if (foamTag(fmt) != FOAM_RRFmt ||
                            foamTag(fmt->foamRRFmt.fmt) != FOAM_Values)
                                return false;
                        Foam values = fmt->foamRRFmt.fmt;
                        if (f->foamRRNew.argc != foamArgc(values))
                                return false;
                        s.kind = VpShape::Het;
                        // Explicit RawRepSize(Type*) carries an unambiguous typed raw layout.
                        for (int i = 0; i < foamArgc(values); ++i) {
                                Foam    size = values->foamValues.argv[i];
                                FoamTag type = FOAM_LIMIT;
                                if (foamIsBCallOf(size, FOAM_BVal_RawRepSize) &&
                                    foamBCallArgc(size) == 1) {
                                        Foam t = size->foamBCall.argv[0];
#define VP_TYPE(a)                                                             \
        if (foamIsBCallOf(t, FOAM_BVal_Type##a))                               \
        type = FOAM_##a
                                        VP_TYPE(SInt);
                                        VP_TYPE(Word);
                                        VP_TYPE(DFlo);
                                        VP_TYPE(SFlo);
                                        VP_TYPE(Rec);
                                        VP_TYPE(Arr);
                                        VP_TYPE(TR);
                                        VP_TYPE(Ptr);
                                        VP_TYPE(Bool);
                                        VP_TYPE(Char);
                                        VP_TYPE(Byte);
                                        VP_TYPE(HInt);
#undef VP_TYPE
                                        if (foamIsBCallOf(t,
                                                          FOAM_BVal_TypeInt128))
                                                type = FOAM_Bits128;
                                }
#define VP_SIZE(a)                                                             \
        if (foamIsBCallOf(size, FOAM_BVal_SizeOf##a))                          \
        type = FOAM_##a
                                VP_SIZE(Nil);
                                VP_SIZE(Char);
                                VP_SIZE(Bool);
                                VP_SIZE(Byte);
                                VP_SIZE(HInt);
                                VP_SIZE(SInt);
                                VP_SIZE(BInt);
                                VP_SIZE(SFlo);
                                VP_SIZE(DFlo);
                                VP_SIZE(Word);
                                VP_SIZE(Clos);
                                VP_SIZE(Ptr);
                                VP_SIZE(Rec);
                                VP_SIZE(Arr);
                                VP_SIZE(TR);
#undef VP_SIZE
                                if (type == FOAM_LIMIT)
                                        type = rawFieldType(size, fmt, i,
                                                            owner);
                                if (type == FOAM_LIMIT)
                                        return false;
                                s.types.push_back(type);
                        }
                }
                else if (foamTag(f) == FOAM_BCall && foamBCallArgc(f) == 1) {
                        const auto *p = vpPair(f->foamBCall.op, true);
                        if (!p || vpReference(p->payload) ||
                            p->payload == FOAM_Box)
                                return false;
                        s.kind = VpShape::ScalarBox;
                        s.pair = p;
                        s.types = {p->payload};
                }
                else
                        return false;
                return !s.types.empty() && s.types.size() <= 32;
        }
        // Return the scalar slot of an aggregate access, with its source local.
        bool
        field(Foam f, const VpShape &s, int &l, int &k)
        {
                Foam    base = nullptr;
                FoamTag type = FOAM_LIMIT;
                k = -1;
                if (s.kind == VpShape::LegacyBox && foamTag(f) == FOAM_Cast &&
                    f->foamCast.type == s.types[0]) {
                        l = vpLoc(f->foamCast.expr);
                        k = 0;
                        return l >= 0;
                }
                if (s.kind == VpShape::ScalarBox &&
                    foamIsBCallOf(f, s.pair->unbox) && foamBCallArgc(f) == 1) {
                        l = vpLoc(f->foamBCall.argv[0]);
                        k = 0;
                        return l >= 0;
                }
                if (s.kind == VpShape::Rec && foamTag(f) == FOAM_RElt &&
                    f->foamRElt.format == s.format) {
                        base = f->foamRElt.expr;
                        k = int(f->foamRElt.field);
                }
                else if (s.kind == VpShape::Arr && foamTag(f) == FOAM_AElt &&
                         f->foamAElt.baseType == s.types[0]) {
                        base = f->foamAElt.expr;
                        if (!vpIndex(f->foamAElt.index, k))
                                return false;
                }
                else if (s.kind == VpShape::Gar && foamTag(f) == FOAM_IRElt &&
                         f->foamIRElt.format == s.format) {
                        base = f->foamIRElt.expr;
                        k = int(f->foamIRElt.field);
                        if (k >= s.header)
                                return false;
                }
                else if (s.kind == VpShape::Gar && foamTag(f) == FOAM_TRElt &&
                         f->foamTRElt.format == s.format) {
                        int i;
                        if (!vpIndex(f->foamTRElt.index, i) || i >= s.extent ||
                            f->foamTRElt.field < 0 ||
                            f->foamTRElt.field >= s.tail)
                                return false;
                        base = f->foamTRElt.expr;
                        k = s.header + i * s.tail + int(f->foamTRElt.field);
                }
                else if (s.kind == VpShape::Het && foamTag(f) == FOAM_AElt) {
                        int i;
                        if (!vpIndex(f->foamAElt.index, i) || i)
                                return false;
                        Foam address = vpView(f->foamAElt.expr);
                        if (foamTag(address) != FOAM_RRElt)
                                return false;
                        Foam fmt = resolve(address->foamRRElt.fmt),
                             expected = resolve(s.allocation->foamRRNew.fmt);
                        if (!foamEqual(fmt, expected))
                                return false;
                        base = address->foamRRElt.data;
                        k = int(address->foamRRElt.field);
                        type = FoamTag(f->foamAElt.baseType);
                }
                else
                        return false;
                Foam raw = vpView(base);
                bool unboxed = false;
                if (Foam source = vpReferencePair(raw, s.carrier()))
                        raw = vpView(source);
                else if (foamTag(raw) == FOAM_BCall &&
                         foamBCallArgc(raw) == 1) {
                        const auto *p = vpPair(raw->foamBCall.op, false);
                        if (!p || p->payload != s.carrier())
                                return false;
                        raw = vpView(raw->foamBCall.argv[0]);
                        unboxed = true;
                }
                l = vpLoc(raw);
                if (l < 0 || l >= count)
                        return false;
                bool boxed =
                        locals->foamDDecl.argv[l]->foamDecl.type == FOAM_Box;
                if (boxed != unboxed)
                        return false;
                return l >= 0 && k >= 0 && k < int(s.types.size()) &&
                       (type == FOAM_LIMIT || type == s.types[k]);
        }
        Foam
        makeField(const VpShape &s, Foam base, int k)
        {
                if (s.kind == VpShape::Rec)
                        return foamNewRElt(s.format, base, k);
                if (s.kind == VpShape::Arr)
                        return foamNewAElt(s.types[0], foamNewSInt(k), base);
                if (s.kind == VpShape::Gar) {
                        if (k < s.header)
                                return foamNewIRElt(s.format, base, k);
                        k -= s.header;
                        return foamNewTRElt(s.format, base,
                                            foamNewSInt(k / s.tail),
                                            k % s.tail);
                }
                return foamNewAElt(
                        s.types[k], foamNewSInt(0),
                        foamNewCast(
                                FOAM_Arr,
                                foamNewRRElt(
                                        base, k,
                                        foamCopy(
                                                s.allocation->foamRRNew.fmt))));
        }
        bool
        cfg()
        {
                std::map<int, int> labels;
                for (int i = 0; i < n; ++i)
                        if (foamTag(body->foamSeq.argv[i]) == FOAM_Label)
                                labels[int(body->foamSeq.argv[i]
                                                   ->foamLabel.label)] = i;
                next.resize(n);
                previous.resize(n);
                reachable.assign(n, false);
                auto edge = [&](int a, int b) {
                        if (b >= 0 && b < n) {
                                next[a].push_back(b);
                                previous[b].push_back(a);
                        }
                };
                for (int i = 0; i < n; ++i) {
                        Foam                      f = body->foamSeq.argv[i];
                        auto                      tag = foamTag(f);
                        bool                      bad = false;
                        std::function<void(Foam)> controls = [&](Foam x) {
                                if (foamTag(x) == FOAM_Catch ||
                                    foamTag(x) == FOAM_Protect)
                                        bad = true;
                                if (x != f && (foamTag(x) == FOAM_Label ||
                                               foamTag(x) == FOAM_If ||
                                               foamTag(x) == FOAM_Goto ||
                                               foamTag(x) == FOAM_Select ||
                                               foamTag(x) == FOAM_Return))
                                        bad = true;
                                foamIter(x, a, controls(*a));
                        };
                        controls(f);
                        if (bad)
                                return false;
                        auto jump = [&](int label) {
                                auto p = labels.find(label);
                                if (p == labels.end())
                                        return false;
                                edge(i, p->second);
                                return true;
                        };
                        if (tag == FOAM_Goto) {
                                if (!jump(int(f->foamGoto.label)))
                                        return false;
                        }
                        else if (tag == FOAM_If) {
                                if (!jump(int(f->foamIf.label)))
                                        return false;
                                edge(i, i + 1);
                        }
                        else if (tag == FOAM_Select) {
                                for (int j = 0; j < foamArgc(f) - 1; ++j)
                                        if (!jump(int(f->foamSelect.argv[j])))
                                                return false;
                        }
                        else if (tag != FOAM_Return)
                                edge(i, i + 1);
                }
                std::vector<int> pending = {0};
                while (!pending.empty()) {
                        int i = pending.back();
                        pending.pop_back();
                        if (reachable[i])
                                continue;
                        reachable[i] = true;
                        for (int j : next[i])
                                pending.push_back(j);
                }
                return true;
        }
        bool
        promote(const std::vector<int> &members)
        {
                if (members.size() > 64)
                        return false;
                std::map<int, int> position;
                for (int l : members)
                        position[l] = int(position.size());
                auto has = [&](int l) { return position.count(l) != 0; };
                auto bit = [&](int l) { return UINT64_C(1) << position.at(l); };
                VpShape s;
                bool    found = false, copy = false;
                int     allocations = 0;
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        if (!assign(f) || !has(vpLoc(f->foamDef.lhs)))
                                continue;
                        VpShape candidate;
                        Foam    rhs = f->foamDef.rhs;
                        if (shape(rhs, candidate, vpLoc(f->foamDef.lhs))) {
                                ++allocations;
                                if (found && !s.same(candidate))
                                        return false;
                                s = candidate;
                                found = true;
                        }
                        else if (has(vpCopyLoc(rhs)))
                                copy = true;
                        else
                                return false;
                }
                if (!found || (!copy && allocations < 2))
                        return false;
                // Check representations on every copy, including tagged container wrappers.
                for (int l : members) {
                        auto t = FoamTag(
                                locals->foamDDecl.argv[l]->foamDecl.type);
                        if (t != s.carrier() && t != FOAM_Word &&
                            !(vpReference(s.carrier()) && t == FOAM_Box))
                                return false;
                }
                auto validCopy = [&](int lhs, Foam rhs) {
                        Foam v = vpView(rhs);
                        int  r = vpCopyLoc(rhs);
                        bool toBox =
                                locals->foamDDecl.argv[lhs]->foamDecl.type ==
                                FOAM_Box;
                        bool fromBox =
                                locals->foamDDecl.argv[r]->foamDecl.type ==
                                FOAM_Box;
                        if (vpReferencePair(v, s.carrier()))
                                return !toBox && !fromBox;
                        if (foamTag(v) == FOAM_BCall) {
                                const VpPair *p = vpPair(v->foamBCall.op, true);
                                bool          boxing = p != nullptr;
                                if (!p)
                                        p = vpPair(v->foamBCall.op, false);
                                return p && p->payload == s.carrier() &&
                                       toBox == boxing && fromBox != boxing;
                        }
                        return toBox == fromBox;
                };
                std::vector<int> init(n, -1), last(n, -1), allocation(n, -1),
                        copies(n, -1), escapes(n, -1);
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        if (!assign(f) || !has(vpLoc(f->foamDef.lhs)))
                                continue;
                        int     l = vpLoc(f->foamDef.lhs);
                        VpShape candidate;
                        if (!shape(f->foamDef.rhs, candidate, l)) {
                                if (!validCopy(l, f->foamDef.rhs))
                                        return false;
                                copies[i] = vpCopyLoc(f->foamDef.rhs);
                                continue;
                        }
                        allocation[i] = l;
                        if (s.kind == VpShape::ScalarBox ||
                            s.kind == VpShape::LegacyBox) {
                                last[i] = l;
                                continue;
                        }
                        std::vector<bool> seen(s.types.size(), false);
                        for (int j = 1; j <= int(s.types.size()); ++j) {
                                if (i + j >= n)
                                        return false;
                                Foam store = body->foamSeq.argv[i + j];
                                int  base, k;
                                if (!assign(store) ||
                                    !field(store->foamDef.lhs, s, base, k) ||
                                    base != l || seen[k] || init[i + j] >= 0)
                                        return false;
                                seen[k] = true;
                                init[i + j] = l;
                        }
                        last[i + int(s.types.size())] = l;
                }
                std::vector<std::uint64_t> uses(n), defs(n), ready(n),
                        unready(n), live(n), in(n), out(n);
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        int  bare = 0, reads = 0, escape = -1;
                        bool bad = false;
                        std::function<void(Foam, bool)> scan =
                                [&](Foam x, bool allowed) {
                                        int l, k;
                                        if (field(x, s, l, k) && has(l)) {
                                                uses[i] |= bit(l);
                                                ++reads;
                                                return;
                                        }
                                        if (foamTag(x) == FOAM_Loc &&
                                            has(int(x->foamLoc.index))) {
                                                l = int(x->foamLoc.index);
                                                uses[i] |= bit(l);
                                                ++bare;
                                                escape = l;
                                                if (!allowed)
                                                        bad = true;
                                                return;
                                        }
                                        auto tag = foamTag(x);
                                        if (tag == FOAM_Cast) {
                                                auto t = FoamTag(
                                                        x->foamCast.type);
                                                scan(x->foamCast.expr,
                                                     allowed &&
                                                             (t == FOAM_Word ||
                                                              vpReference(t)));
                                                return;
                                        }
                                        if (tag == FOAM_NonAssoc) {
                                                scan(x->foamNonAssoc.expr,
                                                     allowed);
                                                return;
                                        }
                                        if (tag == FOAM_Return) {
                                                scan(x->foamReturn.value, true);
                                                return;
                                        }
                                        if (tag == FOAM_Values) {
                                                foamIter(x, a,
                                                         scan(*a, allowed));
                                                return;
                                        }
                                        if (tag == FOAM_CCall) {
                                                scan(x->foamCCall.op, false);
                                                for (int j = 0;
                                                     j < foamBCallArgc(x) - 1;
                                                     ++j)
                                                        scan(x->foamCCall
                                                                     .argv[j],
                                                             true);
                                                return;
                                        }
                                        if (tag == FOAM_OCall) {
                                                scan(x->foamOCall.op, false);
                                                scan(x->foamOCall.env, false);
                                                for (int j = 0;
                                                     j < foamArgc(x) - 3; ++j)
                                                        scan(x->foamOCall
                                                                     .argv[j],
                                                             true);
                                                return;
                                        }
                                        if (tag == FOAM_PCall) {
                                                scan(x->foamPCall.op, false);
                                                for (int j = 0;
                                                     j < foamArgc(x) - 3; ++j)
                                                        scan(x->foamPCall
                                                                     .argv[j],
                                                             true);
                                                return;
                                        }
                                        if (tag == FOAM_BCall) {
                                                const auto *p = vpPair(
                                                        x->foamBCall.op, true);
                                                if (p &&
                                                    p->payload == s.carrier() &&
                                                    vpReference(p->payload) &&
                                                    foamBCallArgc(x) == 1) {
                                                        scan(x->foamBCall
                                                                     .argv[0],
                                                             allowed);
                                                        return;
                                                }
                                        }
                                        foamIter(x, a, scan(*a, false));
                                };
                        if (allocation[i] >= 0) {
                                int l = allocation[i];
                                defs[i] = unready[i] = bit(l);
                                if (s.kind == VpShape::ScalarBox) {
                                        scan(vpView(f->foamDef.rhs)
                                                     ->foamBCall.argv[0],
                                             false);
                                }
                                if (s.kind == VpShape::LegacyBox) {
                                        scan(foamSkipNonAssoc(f->foamDef.rhs)
                                                     ->foamCast.expr,
                                             false);
                                }
                        }
                        else if (copies[i] >= 0) {
                                int l = vpLoc(f->foamDef.lhs);
                                uses[i] = bit(copies[i]);
                                defs[i] = ready[i] = bit(l);
                        }
                        else if (init[i] >= 0) {
                                scan(f->foamDef.rhs, false);
                                if (uses[i] & bit(init[i]))
                                        bad = true;
                        }
                        else if (assign(f)) {
                                int l, k;
                                if (field(f->foamDef.lhs, s, l, k) && has(l))
                                        return false;
                                scan(f->foamDef.lhs, false);
                                scan(f->foamDef.rhs, true);
                        }
                        else
                                scan(f, false);
                        if (last[i] >= 0)
                                ready[i] |= bit(last[i]);
                        if (bad || bare > 1 || (bare && reads))
                                return false;
                        if (bare)
                                escapes[i] = escape;
                }
                bool changed = true;
                while (changed) {
                        changed = false;
                        for (int i = n - 1; i >= 0; --i) {
                                std::uint64_t value = 0;
                                for (int j : next[i])
                                        value |= live[j];
                                out[i] = value;
                                value = (value & ~defs[i]) | uses[i];
                                if (value != live[i]) {
                                        live[i] = value;
                                        changed = true;
                                }
                        }
                }
                for (int i = 0; i < n; ++i)
                        if (escapes[i] >= 0 && out[i])
                                return false;
                std::uint64_t all =
                        members.size() == 64
                                ? UINT64_MAX
                                : (UINT64_C(1) << members.size()) - 1;
                std::fill(in.begin(), in.end(), all);
                std::fill(out.begin(), out.end(), all);
                changed = true;
                while (changed) {
                        changed = false;
                        for (int i = 0; i < n; ++i) {
                                if (!reachable[i])
                                        continue;
                                std::uint64_t value = i == 0 ? 0 : all;
                                for (int j : previous[i])
                                        if (reachable[j])
                                                value &= out[j];
                                in[i] = value;
                                value = (value & ~unready[i]) | ready[i];
                                if (value != out[i]) {
                                        out[i] = value;
                                        changed = true;
                                }
                        }
                }
                for (int i = 0; i < n; ++i)
                        if (reachable[i] && (uses[i] & ~in[i]))
                                return false;
                s.allocation = foamCopy(s.allocation);
                std::map<int, std::vector<int>> slots;
                for (int l : members)
                        for (int k = 0; k < int(s.types.size()); ++k) {
                                int index = count + int(newDecls.size());
                                slots[l].push_back(index);
                                newDecls.push_back(foamNewDecl(
                                        s.types[k], strCopy("promoted"),
                                        s.fieldFormats.empty()
                                                ? emptyFormatSlot
                                                : s.fieldFormats[k]));
                        }
                std::function<Foam(Foam)> rewrite = [&](Foam f) -> Foam {
                        int l, k;
                        if (field(f, s, l, k) && has(l)) {
                                Foam value = foamNewLoc(slots[l][k]);
                                foamFree(f);
                                return value;
                        }
                        foamIter(f, a, *a = rewrite(*a));
                        return f;
                };
                StoRootVector<Foam> statements;
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        if (escapes[i] >= 0) {
                                int  l = escapes[i];
                                Foam allocated;
                                if (s.kind == VpShape::ScalarBox)
                                        allocated = foamNew(
                                                FOAM_BCall, 2, s.pair->box,
                                                foamNewLoc(slots[l][0]));
                                else if (s.kind == VpShape::LegacyBox)
                                        allocated = foamNewCast(
                                                FOAM_Word,
                                                foamNewLoc(slots[l][0]));
                                else
                                        allocated = foamCopy(s.allocation);
                                FoamTag t = FoamTag(locals->foamDDecl.argv[l]
                                                            ->foamDecl.type);
                                if (vpReference(s.carrier()) && t == FOAM_Box) {
                                        for (const auto &p : vpPairs)
                                                if (p.payload == s.carrier()) {
                                                        allocated = foamNew(
                                                                FOAM_BCall, 2,
                                                                p.box,
                                                                allocated);
                                                        break;
                                                }
                                }
                                else if (t != s.carrier())
                                        allocated = foamNewCast(t, allocated);
                                statements.push_back(
                                        foamNewSet(foamNewLoc(l), allocated));
                                if (vpReference(s.carrier()))
                                        for (int k = 0; k < int(s.types.size());
                                             ++k) {
                                                Foam base = foamNewLoc(l);
                                                if (t == FOAM_Box) {
                                                        for (const auto &p :
                                                             vpPairs)
                                                                if (p.payload ==
                                                                    s.carrier()) {
                                                                        base = foamNew(
                                                                                FOAM_BCall,
                                                                                2,
                                                                                p.unbox,
                                                                                base);
                                                                        break;
                                                                }
                                                }
                                                statements.push_back(foamNewSet(
                                                        makeField(s, base, k),
                                                        foamNewLoc(
                                                                slots[l][k])));
                                        }
                        }
                        if (allocation[i] >= 0) {
                                int l = allocation[i];
                                if (s.kind == VpShape::ScalarBox ||
                                    s.kind == VpShape::LegacyBox) {
                                        Foam value =
                                                s.kind == VpShape::ScalarBox
                                                        ? vpView(f->foamDef.rhs)
                                                                  ->foamBCall
                                                                  .argv[0]
                                                        : foamSkipNonAssoc(
                                                                  f->foamDef
                                                                          .rhs)
                                                                  ->foamCast
                                                                  .expr;
                                        statements.push_back(foamNewSet(
                                                foamNewLoc(slots[l][0]),
                                                rewrite(foamCopy(value))));
                                }
                                foamFree(f);
                        }
                        else if (copies[i] >= 0) {
                                int l = vpLoc(f->foamDef.lhs), r = copies[i];
                                for (int k = 0; k < int(s.types.size()); ++k)
                                        statements.push_back(foamNewSet(
                                                foamNewLoc(slots[l][k]),
                                                foamNewLoc(slots[r][k])));
                                foamFree(f);
                        }
                        else
                                statements.push_back(rewrite(f));
                }
                foamFreeNode(body);
                body = foamNewEmpty(FOAM_Seq, statements.size());
                for (int i = 0; i < int(statements.size()); ++i)
                        body->foamSeq.argv[i] = statements[i];
                prog->foamProg.body = body;
                foamFree(s.allocation);
                publish();
                return true;
        }
        void
        publish()
        {
                Foam decls =
                        foamNewEmpty(FOAM_DDecl, count + newDecls.size() + 1);
                decls->foamDDecl.usage = locals->foamDDecl.usage;
                for (int i = 0; i < count; ++i)
                        decls->foamDDecl.argv[i] = locals->foamDDecl.argv[i];
                for (int i = 0; i < int(newDecls.size()); ++i)
                        decls->foamDDecl.argv[count + i] = newDecls[i];
                foamFreeNode(locals);
                locals = decls;
                prog->foamProg.locals = decls;
        }

      public:
        ValuePromotion(Foam p, Foam f)
            : prog(p), formats(f), locals(p->foamProg.locals),
              body(p->foamProg.body), count(foamDDeclArgc(locals)),
              n(foamArgc(body)), parent(count), definitions(count),
              unique(count, nullptr)
        {
                for (int i = 0; i < count; ++i)
                        parent[i] = i;
        }
        void
        run()
        {
                if (foamTag(body) != FOAM_Seq || n == 0 || n > 16384)
                        return;
                // Build components once. Each subsequent promotion changes statement indices,
                // so rebuild CFG and metadata before visiting the next independent component.
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        if (!assign(f))
                                continue;
                        int l = vpLoc(f->foamDef.lhs);
                        if (l < 0 || l >= count)
                                continue;
                        ++definitions[l];
                        unique[l] = f->foamDef.rhs;
                        join(l, vpCopyLoc(f->foamDef.rhs));
                }
                std::vector<bool> seeded(count, false);
                for (int i = 0; i < n; ++i) {
                        Foam f = body->foamSeq.argv[i];
                        if (!assign(f))
                                continue;
                        int     l = vpLoc(f->foamDef.lhs);
                        VpShape candidate;
                        if (l >= 0 && l < count &&
                            shape(f->foamDef.rhs, candidate, l))
                                seeded[root(l)] = true;
                }
                std::map<int, std::vector<int>> groups;
                for (int l = 0; l < count; ++l)
                        if (seeded[root(l)])
                                groups[root(l)].push_back(l);
                bool cfgReady = false;
                for (const auto &g : groups) {
                        if (!cfgReady) {
                                next.clear();
                                previous.clear();
                                n = foamArgc(body);
                                if (!cfg())
                                        break;
                                cfgReady = true;
                        }
                        if (promote(g.second))
                                cfgReady = false;
                }
                if (newDecls.empty())
                        return;
                optSetCPropPending(prog);
                optSetDeadvPending(prog);
                optSetPeepPending(prog);
        }
};
static void
valuePromoteUnit(Foam unit)
{
        Foam defs = unit->foamUnit.defs, formats = unit->foamUnit.formats;
        for (int i = 0; i < foamArgc(defs); ++i) {
                Foam prog = defs->foamDDef.argv[i]->foamDef.rhs;
                if (foamTag(prog) != FOAM_Prog)
                        continue;
                bool changed = false;
                prog->foamProg.body =
                        vpCancel(prog->foamProg.body, prog, formats, changed);
                if (changed) {
                        optSetCPropPending(prog);
                        optSetDeadvPending(prog);
                        optSetPeepPending(prog);
                }
                ValuePromotion(prog, formats).run();
        }
}
} // namespace
#endif
