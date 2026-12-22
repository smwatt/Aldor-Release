/*****************************************************************************
 *
 * of_selftail.cpp: FOAM-to-FOAM self-tail elimination. No invocation
 * wrappers or runtime state.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// FOAM-to-FOAM self-tail elimination. No invocation wrappers or runtime state.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#include "of_selftail.h"
#include "foam.h"
#include "of_retyp.h"
#include <algorithm>
#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace {
using Trees = StoRootVector<Foam>;
using Aliases = std::vector<int>;
struct Binding {
        AInt target = -1;
        bool valid = true;
};
using Bindings = std::map<std::pair<AInt, AInt>, Binding>;
void
walk(Foam f, const std::function<void(Foam)> &visit)
{
        visit(f);
        foamIter(f, a, walk(*a, visit));
}
void
flatten(Foam f, Trees &out)
{
        if (foamTag(f) == FOAM_Seq) {
                for (int i = 0; i < foamArgc(f); ++i)
                        flatten(f->foamSeq.argv[i], out);
        }
        else
                out.push_back(f);
}
Foam
sequence(const Trees &v)
{
        Foam f = foamNewEmpty(FOAM_Seq, v.size());
        for (unsigned i = 0; i < v.size(); ++i)
                f->foamSeq.argv[i] = v[i];
        return f;
}
bool
call(Foam f)
{
        return foamTag(f) == FOAM_OCall || foamTag(f) == FOAM_CCall;
}
Foam
operand(Foam f)
{
        return foamTag(f) == FOAM_OCall ? f->foamOCall.op : f->foamCCall.op;
}
AInt
resultType(Foam f)
{
        return foamTag(f) == FOAM_OCall ? f->foamOCall.type : f->foamCCall.type;
}
/* MFmt is a protocol annotation, not an executed conversion. Only identity
 * casts are administrative. Do not infer that all Word-sized casts are free. */
Foam
wrapped(Foam f)
{
        if (foamTag(f) == FOAM_MFmt)
                return wrapped(f->foamMFmt.value);
        if (foamTag(f) == FOAM_Cast) {
                Foam c = wrapped(f->foamCast.expr);
                return c && resultType(c) == f->foamCast.type ? c
                                                              : Foam(nullptr);
        }
        return call(f) ? f : Foam(nullptr);
}
int
target(Foam c, Foam p, const Bindings &bindings)
{
        Foam op = operand(c);
        if (foamTag(c) == FOAM_OCall && foamTag(op) == FOAM_Const)
                return op->foamConst.index;
        if (foamTag(c) == FOAM_CCall && foamTag(op) == FOAM_Clos &&
            foamTag(op->foamClos.prog) == FOAM_Const)
                return op->foamClos.prog->foamConst.index;
        if (foamTag(c) == FOAM_CCall && foamTag(op) == FOAM_Lex) {
                AInt level = op->foamLex.level;
                if (level < 0 || level >= foamArgc(p->foamProg.levels))
                        return -1;
                auto it =
                        bindings.find({p->foamProg.levels->foamDEnv.argv[level],
                                       op->foamLex.index});
                if (it != bindings.end() && it->second.valid)
                        return it->second.target;
        }
        return -1;
}
/* Literal self Clos is safe: its environment is evaluated once before actuals.
 * A known program in a lexical closure does not prove environment identity. */
bool
sameEnvironment(Foam c)
{
        Foam e;
        if (foamTag(c) == FOAM_OCall)
                e = c->foamOCall.env;
        else {
                Foam op = c->foamCCall.op;
                if (foamTag(op) != FOAM_Clos)
                        return false;
                e = op->foamClos.env;
        }
        return foamTag(e) == FOAM_Env && e->foamEnv.level == 1;
}
std::vector<int>
values(Foam f, const Aliases &a, AInt type)
{
        switch (foamTag(f)) {
        case FOAM_Loc: {
                AInt i = f->foamLoc.index;
                if (i >= 0 && i < (AInt) a.size() && a[i] >= 0)
                        return {a[i]};
                break;
        }
        case FOAM_Values: {
                std::vector<int> v;
                for (int i = 0; i < foamArgc(f); ++i) {
                        auto x = values(f->foamValues.argv[i], a, type);
                        if (x.size() != 1 || x[0] < 0)
                                return {-1};
                        v.push_back(x[0]);
                }
                return v;
        }
        case FOAM_MFmt:
                return values(f->foamMFmt.value, a, type);
        case FOAM_Cast:
                if (f->foamCast.type == type)
                        return values(f->foamCast.expr, a, type);
                break;
        default:
                break;
        }
        return {-1};
}
bool
harmlessCondition(Foam f)
{
        switch (foamTag(f)) {
        case FOAM_Loc:
        case FOAM_Par:
        case FOAM_Bool:
                return true;
        default:
                return false;
        }
}
/* Universal finite-path proof. The active-state set rejects loops. Reads used
 * by If cannot trap; Select is deliberately not elided without range proof. */
bool
forwarding(const Trees &ss, const std::map<AInt, int> &labels, int start,
           Aliases a, const std::vector<int> &expected, AInt type, Foam locals,
           const std::vector<AInt> &types)
{
        using State = std::pair<int, Aliases>;
        std::set<State>                   active;
        std::map<State, bool>             memo;
        int                               fuel = 4096;
        std::function<bool(int, Aliases)> go = [&](int i, Aliases env) {
                if (--fuel < 0 || i < 0 || i >= (int) ss.size())
                        return false;
                State state{i, env};
                if (active.count(state))
                        return false;
                auto old = memo.find(state);
                if (old != memo.end())
                        return old->second;
                active.insert(state);
                Foam f = ss[i];
                bool ok = false;
                auto jump = [&](AInt label) {
                        auto it = labels.find(label);
                        return it == labels.end() ? -1 : it->second;
                };
                switch (foamTag(f)) {
                case FOAM_Return:
                        ok = values(f->foamReturn.value, env, type) == expected;
                        break;
                case FOAM_NOp:
                case FOAM_Label:
                        ok = go(i + 1, env);
                        break;
                case FOAM_Goto:
                        ok = go(jump(f->foamGoto.label), env);
                        break;
                case FOAM_If:
                        if (harmlessCondition(f->foamIf.test))
                                ok = go(i + 1, env) &&
                                     go(jump(f->foamIf.label), env);
                        break;
                case FOAM_Set:
                case FOAM_Def: {
                        Foam lhs = f->foamSet.lhs;
                        if (foamTag(lhs) != FOAM_Loc)
                                break;
                        auto v = values(f->foamSet.rhs, env, type);
                        if (v.size() == 1 && v[0] >= 0 &&
                            lhs->foamLoc.index < (AInt) env.size() &&
                            locals->foamDDecl.argv[lhs->foamLoc.index]
                                            ->foamDecl.type == types[v[0]]) {
                                env[lhs->foamLoc.index] = v[0];
                                ok = go(i + 1, env);
                        }
                        break;
                }
                default:
                        break; // no stores, calls, cleanup, allocation, conversion
                }
                active.erase(state);
                memo[state] = ok;
                return ok;
        };
        return go(start, a);
}
bool
tail(const Trees &ss, const std::map<AInt, int> &labels, int i, Foam c, Foam p,
     const std::vector<AInt> &types)
{
        int  results = types.size();
        Foam s = ss[i];
        if (foamTag(s) == FOAM_Return && wrapped(s->foamReturn.value) == c)
                return true;
        Aliases          a(foamDDeclArgc(p->foamProg.locals), -1);
        std::vector<int> expected;
        if ((foamTag(s) == FOAM_Set || foamTag(s) == FOAM_Def) &&
            wrapped(s->foamSet.rhs) == c) {
                Foam lhs = s->foamSet.lhs;
                if (foamTag(lhs) == FOAM_Loc && results == 1) {
                        if (lhs->foamLoc.index >= (AInt) a.size() ||
                            p->foamProg.locals->foamDDecl
                                            .argv[lhs->foamLoc.index]
                                            ->foamDecl.type != types[0])
                                return false;
                        a[lhs->foamLoc.index] = 0;
                        expected = {0};
                }
                else if (foamTag(lhs) == FOAM_Values &&
                         foamArgc(lhs) == results) {
                        for (int j = 0; j < results; ++j) {
                                Foam v = lhs->foamValues.argv[j];
                                if (foamTag(v) != FOAM_Loc ||
                                    v->foamLoc.index >= (AInt) a.size() ||
                                    a[v->foamLoc.index] >= 0)
                                        return false;
                                if (p->foamProg.locals->foamDDecl
                                            .argv[v->foamLoc.index]
                                            ->foamDecl.type != types[j])
                                        return false;
                                a[v->foamLoc.index] = j;
                                expected.push_back(j);
                        }
                }
                else
                        return false;
        }
        else if (s != c || results != 0)
                return false;
        return forwarding(ss, labels, i + 1, a, expected, resultType(c),
                          p->foamProg.locals, types);
}
/* Reuse the retyper's compatibility lattice, then require an established
 * call/assignment conversion. Its numeric/float promotions are not a promise
 * of bit identity, nor of canonical parameter binding in every backend. */
const char *
argumentConversion(Foam arg, Foam decl, Foam p, Foam unit)
{
        AInt    fmt;
        FoamTag actual = foamExprType(arg, p, unit->foamUnit.formats, nullptr,
                                      nullptr, &fmt);
        FoamTag expected = (FoamTag) decl->foamDecl.type;
        if (actual == expected)
                return nullptr;
        if (retypeTypeJoin(actual, expected) != expected)
                return "argument-type";
        if (expected == FOAM_Word) {
                switch (actual) {
                case FOAM_Nil:
                case FOAM_Ptr:
                case FOAM_Rec:
                case FOAM_Arr:
                case FOAM_RRec:
                case FOAM_TR:
                case FOAM_BInt:
                case FOAM_Env:
                case FOAM_Clos:
                        return nullptr; // existing Cast Word, no payload change
                default:
                        break;
                }
        }
        return "argument-representation-unproved";
}
const char *
exclusion(Foam p, Foam unit)
{
        if (foamArgc(p->foamProg.fluids))
                return "fluid-binding";
        AInt fmt = p->foamProg.levels->foamDEnv.argv[0];
        Foam fmts = unit->foamUnit.formats;
        if (fmt < 0 || fmt >= foamArgc(fmts) ||
            foamDDeclArgc(fmts->foamDFmt.argv[fmt]) != 0)
                return "nonempty-lexical-frame";
        const char *why = nullptr;
        walk(p->foamProg.body, [&](Foam f) {
                switch (foamTag(f)) {
                case FOAM_Catch:
                case FOAM_Protect:
                        why = "handler-or-cleanup";
                        break;
                case FOAM_PushEnv:
                case FOAM_PopEnv:
                        why = "explicit-environment-lifetime";
                        break;
                case FOAM_Env:
                        if (f->foamEnv.level == 0)
                                why = "observable-current-environment";
                        break;
                case FOAM_Lex:
                        if (f->foamLex.level == 0)
                                why = "current-lexical-cell";
                        break;
                case FOAM_PRef:
                        why = "address-exposure";
                        break;
                case FOAM_Clos: {
                        Foam e = f->foamClos.env;
                        if (foamTag(e) != FOAM_Nil &&
                            !(foamTag(e) == FOAM_Env && e->foamEnv.level > 0))
                                why = "escaping-or-uncertain-environment";
                        break;
                }
                case FOAM_Set:
                case FOAM_Def: {
                        walk(f->foamSet.lhs, [&](Foam lhs) {
                                if (foamTag(lhs) == FOAM_Fluid)
                                        why = "fluid-store";
                                if (foamTag(lhs) == FOAM_RElt ||
                                    foamTag(lhs) == FOAM_IRElt) {
                                        AInt k = lhs->foamRElt.format;
                                        if (k < 0 || k >= foamArgc(fmts)) {
                                                why = "uncertain-record-store";
                                                return;
                                        }
                                        Foam ds = fmts->foamDFmt.argv[k];
                                        if (foamDDeclArgc(ds) == 1 &&
                                            strEqual(ds->foamDDecl.argv[0]
                                                             ->foamDecl.id,
                                                     "value"))
                                                why = "possible-fluid-cell-store";
                                }
                        });
                        break;
                }
                case FOAM_PCall: {
                        Foam op = f->foamPCall.op;
                        if (foamTag(op) == FOAM_Glo) {
                                String name = foamUnitGlobals(unit)
                                                      ->foamDDecl
                                                      .argv[op->foamGlo.index]
                                                      ->foamGDecl.id;
                                if (strEqual(name, "fiAddFluid") ||
                                    strEqual(name, "fiSetFluid") ||
                                    strEqual(name, "fiKillFluid"))
                                        why = "fluid-helper";
                        }
                        break;
                }
                default:
                        break;
                }
        });
        return why;
}
/* Remove only statements unreachable after the new gotos. Shared forwarding
 * blocks remain when reached from a non-transformed predecessor. */
Trees
reachable(const Trees &ss)
{
        std::map<AInt, int> labels;
        for (unsigned i = 0; i < ss.size(); ++i)
                if (foamTag(ss[i]) == FOAM_Label)
                        labels[ss[i]->foamLabel.label] = i;
        std::set<int>    seen;
        std::vector<int> todo{0};
        while (!todo.empty()) {
                int i = todo.back();
                todo.pop_back();
                if (i < 0 || i >= (int) ss.size() || !seen.insert(i).second)
                        continue;
                Foam f = ss[i];
                auto add = [&](AInt lab) {
                        auto x = labels.find(lab);
                        if (x != labels.end())
                                todo.push_back(x->second);
                };
                switch (foamTag(f)) {
                case FOAM_Goto:
                        add(f->foamGoto.label);
                        break;
                case FOAM_If:
                        add(f->foamIf.label);
                        todo.push_back(i + 1);
                        break;
                case FOAM_Select:
                        for (int j = 0; j < foamArgc(f) - 1; ++j)
                                add(f->foamSelect.argv[j]);
                        break;
                case FOAM_Return:
                case FOAM_Throw:
                        break;
                default:
                        todo.push_back(i + 1);
                        break;
                }
        }
        Trees out;
        for (unsigned i = 0; i < ss.size(); ++i)
                if (seen.count(i))
                        out.push_back(ss[i]);
                else
                        foamFree(ss[i]);
        return out;
}
}

void
selfTailUnit(Foam unit, SelfTailObserver observer, void *context)
{
        Bindings bindings;
        Foam     defs = unit->foamUnit.defs;
        // Discovery only for lexical targets: never sufficient to reuse env.
        for (int i = 0; i < foamArgc(defs); ++i) {
                Foam d = defs->foamDDef.argv[i];
                if (foamTag(d->foamDef.rhs) != FOAM_Prog)
                        continue;
                Foam p = d->foamDef.rhs;
                walk(p->foamProg.body, [&](Foam f) {
                        if (foamTag(f) != FOAM_Set && foamTag(f) != FOAM_Def)
                                return;
                        Foam lhs = f->foamSet.lhs;
                        if (foamTag(lhs) != FOAM_Lex)
                                return;
                        AInt level = lhs->foamLex.level;
                        if (level >= foamArgc(p->foamProg.levels))
                                return;
                        auto &b = bindings[{
                                p->foamProg.levels->foamDEnv.argv[level],
                                lhs->foamLex.index}];
                        Foam  rhs = f->foamSet.rhs;
                        int id = foamTag(rhs) == FOAM_Clos &&
                                                 foamTag(rhs->foamClos.prog) ==
                                                         FOAM_Const
                                         ? rhs->foamClos.prog->foamConst.index
                                         : -1;
                        if (b.target >= 0 && b.target != id)
                                b.valid = false;
                        if (id < 0)
                                b.valid = false;
                        else
                                b.target = id;
                });
        }
        bool mutableClosures = false;
        walk(unit, [&](Foam f) {
                if ((foamTag(f) == FOAM_Set || foamTag(f) == FOAM_Def) &&
                    (foamTag(f->foamSet.lhs) == FOAM_CProg ||
                     foamTag(f->foamSet.lhs) == FOAM_CEnv))
                        mutableClosures = true;
        });
        if (mutableClosures)
                bindings.clear();
        for (int k = 0; k < foamArgc(defs); ++k) {
                Foam d = defs->foamDDef.argv[k];
                if (foamTag(d->foamDef.lhs) != FOAM_Const ||
                    foamTag(d->foamDef.rhs) != FOAM_Prog)
                        continue;
                AInt  index = d->foamDef.lhs->foamConst.index;
                Foam  p = d->foamDef.rhs;
                Trees ss;
                flatten(p->foamProg.body, ss);
                std::map<AInt, int> labels;
                AInt                entry = p->foamProg.nLabels;
                for (unsigned i = 0; i < ss.size(); ++i)
                        if (foamTag(ss[i]) == FOAM_Label) {
                                labels[ss[i]->foamLabel.label] = i;
                                entry = std::max(entry,
                                                 ss[i]->foamLabel.label + 1);
                        }
#ifdef NEW_FORMATS
                Foam params = foamUnitParams(unit)
                                      ->foamDDecl.argv[p->foamProg.params];
#else
                Foam params = p->foamProg.params;
#endif
                std::vector<AInt> types;
                if (p->foamProg.retType != FOAM_NOp)
                        types.push_back(p->foamProg.retType);
                else if (p->foamProg.format > emptyFormatSlot &&
                         p->foamProg.format <
                                 foamArgc(unit->foamUnit.formats)) {
                        Foam ds = unit->foamUnit.formats->foamDFmt
                                          .argv[p->foamProg.format];
                        for (int j = 0; j < foamDDeclArgc(ds); ++j)
                                types.push_back(
                                        ds->foamDDecl.argv[j]->foamDecl.type);
                }
                std::map<int, Foam, std::less<int>,
                         StoRootAllocator<std::pair<const int, Foam>>>
                            chosen;
                const char *reject = exclusion(p, unit);
                for (unsigned i = 0; i < ss.size(); ++i)
                        walk(ss[i], [&](Foam c) {
                                if (!call(c) || target(c, p, bindings) != index)
                                        return;
                                const char *why = "not-tail";
                                if (tail(ss, labels, i, c, p, types)) {
                                        why = reject;
                                        if (!why && !sameEnvironment(c))
                                                why = "callee-environment-unproved";
                                        if (!why && resultType(c) !=
                                                            p->foamProg.retType)
                                                why = "return-type";
                                        int argc =
                                                foamArgc(c) -
                                                (foamTag(c) == FOAM_OCall ? 3
                                                                          : 2);
                                        if (!why &&
                                            argc != foamDDeclArgc(params))
                                                why = "arity";
                                        for (int j = 0; !why && j < argc; ++j) {
                                                Foam arg =
                                                        foamTag(c) == FOAM_OCall
                                                                ? c->foamOCall
                                                                          .argv[j]
                                                                : c->foamCCall.argv
                                                                          [j];
                                                why = argumentConversion(
                                                        arg,
                                                        params->foamDDecl
                                                                .argv[j],
                                                        p, unit);
                                        }
                                        if (!why) {
                                                chosen[i] = c;
                                                why = "transformed";
                                        }
                                }
                                if (observer)
                                        observer(context, index, i, why);
                        });
                if (chosen.empty())
                        continue;
                Trees decls;
                for (int i = 0; i < foamDDeclArgc(p->foamProg.locals); ++i)
                        decls.push_back(foamCopy(
                                p->foamProg.locals->foamDDecl.argv[i]));
                auto temp = [&](AInt ty, AInt fmt) {
                        AInt n = decls.size();
                        decls.push_back(foamNewDecl((FoamTag) ty,
                                                    strCopy("selfTail"), fmt));
                        return n;
                };
                Trees out{foamNewLabel(entry)};
                for (unsigned i = 0; i < ss.size(); ++i) {
                        auto it = chosen.find(i);
                        if (it == chosen.end()) {
                                out.push_back(foamCopy(ss[i]));
                                continue;
                        }
                        Foam c = it->second;
                        bool open = foamTag(c) == FOAM_OCall;
                        // OCall's proven Const and Env 1 are pure operands: no
                        // value materialization is needed (Prog is not a first-
                        // class value in every backend). Preserve construction
                        // and evaluation of a literal closed-call operand.
                        if (!open) {
                                AInt op = temp(FOAM_Clos, emptyFormatSlot);
                                out.push_back(foamNewSet(foamNewLoc(op),
                                                         foamCopy(operand(c))));
                        }
                        std::vector<AInt> actuals;
                        for (int j = 0; j < foamDDeclArgc(params); ++j) {
                                Foam decl = params->foamDDecl.argv[j];
                                AInt n = temp(decl->foamDecl.type,
                                              decl->foamDecl.format);
                                actuals.push_back(n);
                                Foam arg = open ? c->foamOCall.argv[j]
                                                : c->foamCCall.argv[j];
                                Foam value = foamCopy(arg);
                                AInt fmt;
                                if (foamExprType(arg, p, unit->foamUnit.formats,
                                                 nullptr, nullptr,
                                                 &fmt) != decl->foamDecl.type)
                                        value = foamNewCast(
                                                (FoamTag) decl->foamDecl.type,
                                                value);
                                out.push_back(foamNewSet(foamNewLoc(n), value));
                        }
                        for (unsigned j = 0; j < actuals.size(); ++j)
                                out.push_back(foamNewSet(
                                        foamNewPar(j), foamNewLoc(actuals[j])));
                        out.push_back(foamNewGoto(entry));
                }
                out = reachable(out);
                Foam locals = foamNewEmpty(FOAM_DDecl, decls.size() + 1);
                locals->foamDDecl.usage = FOAM_DDecl_Local;
                for (unsigned i = 0; i < decls.size(); ++i)
                        locals->foamDDecl.argv[i] = decls[i];
                foamFree(p->foamProg.locals);
                p->foamProg.locals = locals;
                foamFree(p->foamProg.body);
                p->foamProg.body = sequence(out);
                p->foamProg.nLabels = entry + 1;
        }
}
