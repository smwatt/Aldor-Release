/*****************************************************************************
 *
 * gf_data.cpp: Source lowering for representation-dependent internal Aldor
 * calls.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 * Source lowering for representation-dependent internal Aldor calls.
 * The semantic signature generates ordinary FOAM, not a runtime signature
 * interpreter. No old entry, closure field or transfer contract is changed.
 */
#include "gf_data.h"
#include "gf_util.h"
#include "gf_prog.h"
#include "foam_c0.h"
#include "genfoam.h"
#include "optfoam.h"
#include "of_inlin.h"
#include "foamscalarsem.h"
#include <vector>

const std::vector<FoamTag> &
gen0DataCallCarriers()
{
        static const std::vector<FoamTag> carriers = [] {
                std::vector<FoamTag> result = {
                        FOAM_Word,   FOAM_Box,    FOAM_Char,   FOAM_Bool,
                        FOAM_Byte,   FOAM_HInt,   FOAM_SInt,   FOAM_SFlo,
                        FOAM_DFlo,   FOAM_Bits1,  FOAM_Bits2,  FOAM_Bits4,
                        FOAM_Bits8,  FOAM_Bits16, FOAM_Bits32, FOAM_Bits64,
                        FOAM_Bits128};
                // The shared reference classifier owns this set. Reference
                // transport retains pointers; it never copies object payloads.
                for (int tag = 0; tag < FOAM_TAG_LIMIT; ++tag)
                        if (foamIsReferenceCarrier(tag))
                                result.push_back(FoamTag(tag));
                return result;
        }();
        return carriers;
}

namespace {
FoamTag
callCarrier(FoamTag natural)
{
        // Captured reference layouts carry no client record/element format.
        // Use the existing opaque pointer/Word ABI on both sides of the typed
        // entry, rather than inventing a format (or passing T** as void**).
        if (natural == FOAM_Arr)
                return FOAM_Ptr;
        if (natural == FOAM_Rec || natural == FOAM_TR)
                return FOAM_Word;
        return natural;
}
Foam
call(FoamBValTag op, std::initializer_list<Foam> args)
{
        Foam f = foamNewEmpty(FOAM_BCall, args.size() + 1);
        f->foamBCall.op = op;
        unsigned i = 0;
        for (Foam arg : args)
                f->foamBCall.argv[i++] = arg;
        return f;
}
void
emit(Foam f)
{
        gen0AddStmt(f, NULL);
}
Foam
keep(Foam f, FoamTag tag)
{
        Foam loc = gen0TempLocal(tag);
        emit(foamNewSet(foamCopy(loc), f));
        return loc;
}
Foam
plus(Foam a, Foam b)
{
        return call(FOAM_BVal_SIntPlus, {a, b});
}
Foam
ne(Foam a, Foam b)
{
        return call(FOAM_BVal_SIntNE, {a, b});
}
Foam
queryLayout(Foam domain)
{
        // Keep the old scalar-only runtime query intact for compatible AO.
        // This additive query describes a layout; this compiler's one shared
        // call-capability set establishes which descriptions it can transport.
        Foam code = keep(gen0BuiltinCCall(FOAM_Word, "domainDataLayout",
                                          "runtime", 1, domain),
                         FOAM_Word);
        AInt valid = gen0NLabels()++;
        for (FoamTag carrier : gen0DataCallCarriers())
                emit(foamNewIf(
                        call(FOAM_BVal_SIntEQ,
                             {foamNewCast(FOAM_SInt, foamCopy(code)),
                              foamNewSInt(gen0DataCarrierLayoutCode(carrier))}),
                        valid));
        emit(call(FOAM_BVal_Halt, {foamNewSInt(FOAM_Halt_BadDependentType)}));
        emit(foamNewLabel(valid));
        return code;
}
Foam
layoutCode(TForm tf)
{
        tf = tfDefineeType(tf);
        for (gfDataLayout *p = gen0State->dataLayouts; p; p = p->next)
                if (tfEqual(p->type, tf))
                        return foamNewCast(FOAM_SInt, foamCopy(p->code));
        // runtime.as SingleInteger uses the ordinary Word ABI. Keep the
        // closure prototype exact; convert only the resulting scalar code.
        Foam code = queryLayout(genFoamType(tfExpr(tf)));
        if (gen0State->dataLayoutSeeding) {
                gfDataLayout *p = (gfDataLayout *) stoAlloc(
                        OB_Other, sizeof(gfDataLayout));
                p->type = tf;
                p->code = foamCopy(code);
                p->next = gen0State->dataLayouts;
                gen0State->dataLayouts = p;
        }
        return foamNewCast(FOAM_SInt, code);
}
// The branch bodies publish only after every source value has been captured.
template <class Yes, class No>
void
branch(Foam cond, Yes yes, No no)
{
        AInt t = gen0NLabels()++, end = gen0NLabels()++;
        emit(foamNewIf(cond, t));
        no();
        emit(foamNewGoto(end));
        emit(foamNewLabel(t));
        yes();
        emit(foamNewLabel(end));
}
Foam
choose(Foam cond, Foam yes, Foam no, FoamTag tag)
{
        Foam loc = gen0TempLocal(tag);
        branch(
                cond, [&] { emit(foamNewSet(foamCopy(loc), yes)); },
                [&] { emit(foamNewSet(foamCopy(loc), no)); });
        return loc;
}
unsigned
transportWords(FoamTag carrier)
{
        auto target = optScalarTarget();
        // RepCell word accessors use the existing native64 low/high contract.
        // Other target models do not establish an executable C/D runtime port.
        if (target.wordWidth != FI_GENERIC_ABI_WORD_BITS)
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        "DataType call transport requires the supported native64 target");
        unsigned bits = foamRepresentationWidth(carrier, target);
        // Ordinary reference components use the established one-Word carrier,
        // not an inline copy of the referenced object's format.
        return bits ? (bits + target.wordWidth - 1) / target.wordWidth : 1;
}
Foam
width(TForm tf)
{
        tf = tfDefineeType(tf);
        FoamTag carrier = gen0Type(tf, NULL);
        if (carrier != FOAM_RepCell)
                return foamNewSInt(transportWords(carrier));
        Foam layout = layoutCode(tf);
        return keep(
                plus(foamNewSInt(1),
                     foamNewCast(FOAM_SInt,
                                 call(FOAM_BVal_SIntEQ,
                                      {layout,
                                       foamNewSInt(gen0DataCarrierLayoutCode(
                                               FOAM_Bits128))}))),
                FOAM_SInt);
}
struct Plan {
        StoRootVector<Foam> widths, offsets;
        Foam                extent, wide;
        static StoRootVector<TForm>
        components(TForm map, bool results)
        {
                int n = results ? tfMapRetc(map) : tfMapArgc(map);
                StoRootVector<TForm> types;
                for (int i = 0; i < n; ++i)
                        types.push_back(results ? tfMapRetN(map, i)
                                                : tfMapArgN(map, i));
                return types;
        }
        static std::vector<int>
        argumentOrder(TForm map)
        {
                std::vector<int> order;
                for (int i = 0; i < tfMapArgc(map); ++i)
                        if (gen0DataControl(tfMapArgN(map, i)))
                                order.push_back(i);
                for (int i = 0; i < tfMapArgc(map); ++i)
                        if (!gen0DataControl(tfMapArgN(map, i)))
                                order.push_back(i);
                return order;
        }
        Plan(TForm map, bool results)
            : Plan(components(map, results),
                   results ? std::vector<int>{} : argumentOrder(map))
        {
        }
        Plan(const StoRootVector<TForm> &types, std::vector<int> order = {})
        {
                int n = types.size();
                if (order.empty())
                        for (int i = 0; i < n; ++i)
                                order.push_back(i);
                widths.resize(n);
                offsets.resize(n);
                for (int i = 0; i < n; ++i)
                        widths[i] = width(types[i]);
                Foam sum = foamNewSInt(0);
                for (int i : order) {
                        offsets[i] = keep(sum, FOAM_SInt);
                        sum = plus(foamCopy(offsets[i]), foamCopy(widths[i]));
                }
                extent = keep(sum, FOAM_SInt);
                wide = ne(foamCopy(extent), foamNewSInt(n));
        }
};
Foam
get(Foam extent, Foam offset)
{
        return call(FOAM_BVal_DataBufferGet, {extent, offset});
}
void
put(Foam extent, Foam offset, Foam value)
{
        emit(call(FOAM_BVal_DataBufferSet, {extent, offset, value}));
}
void
storage(FoamBValTag op, Foam extent)
{
        branch(
                call(FOAM_BVal_SIntLT, {foamNewSInt(FI_GENERIC_TRANSFER_WORDS),
                                        foamCopy(extent)}),
                [&] { emit(call(op, {extent})); }, [] {});
}
Foam
low(Foam value)
{
        return call(FOAM_BVal_RepCellLow, {value});
}
Foam
high(Foam value)
{
        return call(FOAM_BVal_RepCellHigh, {value});
}
Foam
cell(Foam value, FoamTag tag)
{
        if (tag == FOAM_RepCell)
                return value;
        // Preserve the existing Box encoding, including managed references.
        if (tag == FOAM_Box)
                value = foamNewCast(FOAM_Word, value);
        // Ordinary closures/records carry protected native pointers in Word.
        if (!tfDataCarrierSupported(tag))
                value = foamNewCast(FOAM_Word, value);
        return foamNewCast(FOAM_RepCell, value);
}
Foam
unpack(Foam value, FoamTag tag)
{
        if (tag == FOAM_RepCell)
                return value;
        if (tag == FOAM_Box)
                return foamNewCast(FOAM_Box, foamNewCast(FOAM_Word, value));
        if (!tfDataCarrierSupported(tag))
                value = foamNewCast(FOAM_Word, value);
        return foamNewCast(tag, value);
}
Foam
readCell(Foam extent, Foam offset, Foam words, Foam captured = NULL)
{
        auto read = [&](Foam at) {
                return captured ? foamNewAElt(FOAM_Word, at, foamCopy(captured))
                                : get(foamCopy(extent), at);
        };
        Foam lo = keep(read(foamCopy(offset)), FOAM_Word);
        Foam hi = choose(ne(foamCopy(words), foamNewSInt(1)),
                         read(plus(offset, foamNewSInt(1))),
                         foamNewCast(FOAM_Word, foamNewSInt(0)), FOAM_Word);
        return call(FOAM_BVal_RepCellJoin, {lo, hi});
}
void
writeCell(Foam extent, Foam offset, Foam words, Foam value)
{
        put(foamCopy(extent), foamCopy(offset), low(foamCopy(value)));
        branch(
                ne(words, foamNewSInt(1)),
                [&] { put(extent, plus(offset, foamNewSInt(1)), high(value)); },
                [] {});
}
// New C/D entry: (Env, mode, slot0, slot1) -> Word. Mode is zero for
// one-word payloads, otherwise the complete buffered argument extent.
// This prefix removes the type-location/layout-decision cycle for any number
// of explicit type operands. Captured types require no additional arguments.
Foam
incoming(int i, int argc, Foam captured)
{
        Foam normal = i < 2 ? foamNewPar(i + 1)
                            : foamNewAElt(FOAM_Word, foamNewSInt(i - 2),
                                          foamCopy(captured));
        return choose(
                ne(foamNewPar(0), foamNewCast(FOAM_Word, foamNewSInt(0))),
                foamNewAElt(FOAM_Word, foamNewSInt(i), foamCopy(captured)),
                normal, FOAM_Word);
}
}

AInt
gen0DataCarrierLayoutCode(FoamTag carrier)
{
        return 1024 + carrier + (carrier == FOAM_Word ? 256 : 0);
}
Foam
gen0DataRuntimeLayout(TForm domain)
{
        return layoutCode(domain);
}
Foam
gen0DataPack(Foam value, FoamTag carrier)
{
        return cell(value, carrier);
}
Foam
gen0DataUnpack(Foam value, FoamTag carrier)
{
        return unpack(value, carrier);
}

bool
gen0DataControl(TForm tf)
{
        tf = tfDefineeType(tf);
        return tfIsDataType(tf) || tfIsDataCategory(tf);
}
bool
gen0DataValue(TForm type)
{
        // gen0Type also materializes ordinary Record formats. Only ask it
        // about an intrinsic domain, following its declaration/alias passes.
        TForm value = tfDefineeType(type);
        bool  intrinsic = tfIsIntrinsicDomain(value) ||
                          tfIsIntrinsicDomain(tfDefineeBaseType(value));
        return intrinsic && gen0Type(type, NULL) == FOAM_RepCell;
}
bool
gen0DataStoredValue(TForm type)
{
        // A domain table has Word slots. Only natural DataType values use
        // the typed codec here; legacy machine values and closures retain
        // their established export protocol.
        TForm value = tfDefineeType(type);
        bool  intrinsic = tfIsIntrinsicDomain(value) ||
                          tfIsIntrinsicDomain(tfDefineeBaseType(value));
        return intrinsic && gen0Type(type, NULL) != FOAM_Word;
}
bool
gen0DataMap(TForm map)
{
        if (!tfIsMap(map))
                return false;
        for (int i = 0; i < tfMapArgc(map); ++i)
                if (gen0DataValue(tfMapArgN(map, i)))
                        return true;
        for (int i = 0; i < tfMapRetc(map); ++i)
                if (gen0DataValue(tfMapRetN(map, i)))
                        return true;
        return false;
}
bool
gen0DataTypedMap(TForm map)
{
        if (!gen0DataMap(map))
                return false;
        for (int i = 0; i < tfMapArgc(map); ++i)
                if (gen0DataControl(tfMapArgN(map, i)))
                        return false;
        return true;
}
void
gen0DataDecode(TForm map)
{
        FoamList oldLines = gen0State->lines;
        gen0State->lines = listNil<Foam>;
        StoRootVector<Foam> params;
        for (FoamList p = listNReverse<Foam>(gen0State->dataParameters); p;
             p = cdr(p))
                params.push_back(car(p));
        gen0State->dataParameters = listNil<Foam>;
        int n = tfMapArgc(map);
        assert(int(params.size())==n);
        // Explicit entry effect: backends capture before allocating the
        // activation, and the inliner preserves that ordering before PushEnv.
        Foam             captured = keep(call(FOAM_BVal_DataBufferCapture,
                                              {foamNewPar(0), foamNewSInt(n)}),
                                         FOAM_Arr);
        std::vector<int> order = Plan::argumentOrder(map), positions(n);
        for (int i = 0; i < n; ++i)
                positions[order[i]] = i;
        // Decode control operands first, without querying any layout or using
        // offsets determined by that layout. The mode is an explicit prefix.
        for (int i = 0; i < n; ++i)
                if (gen0DataControl(tfMapArgN(map, i)))
                        emit(foamNewSet(foamCopy(params[i]),
                                        incoming(positions[i], n, captured)));
        gen0State->dataLayoutSeeding = true;
        Plan plan(map, false);
        for (int i = 0; i < tfMapRetc(map); ++i)
                if (gen0Type(tfMapRetN(map, i), NULL) == FOAM_RepCell)
                        (void) layoutCode(tfMapRetN(map, i));
        gen0State->dataLayoutSeeding = false;
        // A valid buffered extent is exact, not merely within the maximum
        // capacity. Reject a layout/mode disagreement before decoding values.
        Foam expected =
                choose(foamCopy(plan.wide),
                       foamNewCast(FOAM_Word, foamCopy(plan.extent)),
                       foamNewCast(FOAM_Word, foamNewSInt(0)), FOAM_Word);
        branch(
                ne(foamNewPar(0), expected),
                [&] {
                        emit(call(FOAM_BVal_Halt,
                                  {foamNewSInt(FOAM_Halt_BadDependentType)}));
                },
                [] {});
        for (int i = 0; i < n; ++i) {
                if (gen0DataControl(tfMapArgN(map, i)))
                        continue;
                FoamTag tag = gen0Type(tfMapArgN(map, i), NULL);
                branch(
                        ne(foamNewPar(0),
                           foamNewCast(FOAM_Word, foamNewSInt(0))),
                        [&] {
                                emit(foamNewSet(
                                        foamCopy(params[i]),
                                        unpack(readCell(
                                                       foamCopy(plan.extent),
                                                       foamCopy(
                                                               plan.offsets[i]),
                                                       foamCopy(plan.widths[i]),
                                                       captured),
                                               tag)));
                        },
                        [&] {
                                Foam v = cell(
                                        incoming(positions[i], n, captured),
                                        FOAM_Word);
                                emit(foamNewSet(foamCopy(params[i]),
                                                unpack(v, tag)));
                        });
        }
        gen0State->inits =
                listNConcat<Foam>(gen0State->inits, gen0State->lines);
        gen0State->lines = oldLines;
}
Foam
gen0DataReturn(Foam value)
{
        TForm map = gen0State->type;
        int   n = tfMapRetc(map);
        while (n > 1 && foamTag(value) == FOAM_NonAssoc)
                value = foamArgv(value)[0].code;
        gfDataTail *tail = gen0State->dataTail;
        if (tail && tail->after == gen0State->lines &&
            (!n || foamEqual(value, tail->value))) {
                // Same semantic result signature and no intervening work:
                // forward the existing result protocol without unpack/repack.
                // Normal musttail/fluid/environment checks still govern the
                // resulting ordinary FOAM call/return pair.
                gen0State->lines = tail->prefix;
                return foamCopy(tail->primary);
        }
        if (!n)
                return foamNewCast(FOAM_Word, foamNewSInt(0));
        if (n > 1 && foamTag(value) != FOAM_Values)
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        strPrintf(
                                "Unexpected DataType multiple-result node: %s",
                                foamInfo(foamTag(value)).str));
        StoRootVector<Foam> cells;
        for (int i = 0; i < n; ++i) {
                Foam v = n == 1 ? value : value->foamValues.argv[i];
                cells.push_back(keep(cell(v, gen0Type(tfMapRetN(map, i), NULL)),
                                     FOAM_RepCell));
        }
        Plan plan(map, true);
        Foam result = gen0TempLocal(FOAM_Word);
        branch(
                foamCopy(plan.wide),
                [&] {
                        storage(FOAM_BVal_DataBufferEnsure,
                                foamCopy(plan.extent));
                        for (int i = 0; i < n; ++i)
                                writeCell(foamCopy(plan.extent),
                                          foamCopy(plan.offsets[i]),
                                          foamCopy(plan.widths[i]),
                                          foamCopy(cells[i]));
                        emit(foamNewSet(
                                foamCopy(result),
                                foamNewCast(FOAM_Word, foamNewSInt(0))));
                },
                [&] {
                        storage(FOAM_BVal_DataBufferEnsure, foamNewSInt(n - 1));
                        for (int i = 1; i < n; ++i)
                                put(foamNewSInt(n - 1), foamNewSInt(i - 1),
                                    low(foamCopy(cells[i])));
                        emit(foamNewSet(foamCopy(result),
                                        low(foamCopy(cells[0]))));
                });
        return result;
}
namespace {
Foam
typedCall(Foam closure, Foam *args, AbSyn apply,
          const StoRootVector<TForm> &inputs,
          const StoRootVector<TForm> &outputs)
{
        TForm variable = NULL;
        for (TForm type : inputs)
                if (gen0Type(type, NULL) == FOAM_RepCell) {
                        type = tfDefineeType(type);
                        if (variable && !tfEqual(variable, type))
                                comsgFatal(
                                        apply, ALDOR_E_ExplicitMsg,
                                        "Typed closure calls with independent runtime layouts are not implemented");
                        variable = type;
                }
        for (TForm type : outputs)
                if (gen0Type(type, NULL) == FOAM_RepCell) {
                        type = tfDefineeType(type);
                        if (variable && !tfEqual(variable, type))
                                comsgFatal(
                                        apply, ALDOR_E_ExplicitMsg,
                                        "Typed closure results with independent runtime layouts are not implemented");
                        variable = type;
                }
        closure = keep(closure, FOAM_Clos);
        StoRootVector<Foam> cells, results;
        for (unsigned i = 0; i < inputs.size(); ++i)
                cells.push_back(keep(cell(args[i], gen0Type(inputs[i], NULL)),
                                     FOAM_RepCell));
        for (unsigned i = 0; i < outputs.size(); ++i)
                results.push_back(gen0TempLocal(FOAM_RepCell));
        Foam code = variable ? layoutCode(variable) : NULL;
        emit(foamNewEEnsure(foamNewCEnv(foamCopy(closure))));
        auto invokeTyped = [&](FoamTag carrier) {
                Foam *av;
                auto  physical = [&](TForm type) {
                        FoamTag tag = gen0Type(type, NULL);
                        return callCarrier(tag == FOAM_RepCell ? carrier : tag);
                };
                int     n = inputs.size(), nr = outputs.size();
                FoamTag ret = nr == 1 ? physical(outputs[0]) : FOAM_NOp;
                Foam invoke = gen0CCallFrFoam(ret, foamCopy(closure), n, &av);
                for (int i = 0; i < n; ++i)
                        av[i] = unpack(foamCopy(cells[i]), physical(inputs[i]));
                if (nr == 1)
                        emit(foamNewSet(foamCopy(results[0]),
                                        cell(invoke, ret)));
                else if (!nr)
                        emit(invoke);
                else {
                        std::vector<FoamTag> tags;
                        Foam targets = foamNewEmpty(FOAM_Values, nr);
                        for (int i = 0; i < nr; ++i) {
                                tags.push_back(physical(outputs[i]));
                                targets->foamValues.argv[i] =
                                        gen0TempLocal(tags.back());
                        }
                        emit(foamNewSet(foamCopy(targets),
                                        foamNewMFmt(gen0MFmtNumberForSig(
                                                            nr, tags.data()),
                                                    invoke)));
                        for (int i = 0; i < nr; ++i)
                                emit(foamNewSet(
                                        foamCopy(results[i]),
                                        cell(targets->foamValues.argv[i],
                                             tags[i])));
                }
        };
        if (!variable) {
                // A separately compiled captured-DataType export may have a
                // fully concrete result at this client. Its constructor has
                // already published the matching typed closure. Do not query
                // an absent runtime variable (or a producer's formal parameter).
                invokeTyped(FOAM_LIMIT);
        }
        else {
                AInt end = gen0NLabels()++;
                for (FoamTag carrier : gen0DataCallCarriers()) {
                        AInt next = gen0NLabels()++;
                        AInt encoding = gen0DataCarrierLayoutCode(carrier);
                        emit(foamNewIf(
                                ne(foamCopy(code), foamNewSInt(encoding)),
                                next));
                        invokeTyped(carrier);
                        emit(foamNewGoto(end));
                        emit(foamNewLabel(next));
                }
                emit(call(FOAM_BVal_Halt,
                          {foamNewSInt(FOAM_Halt_BadDependentType)}));
                emit(foamNewLabel(end));
        }
        if (outputs.empty())
                return NULL;
        if (outputs.size() == 1)
                return unpack(results[0], gen0Type(outputs[0], NULL));
        Foam values = foamNewEmpty(FOAM_Values, results.size());
        for (unsigned i = 0; i < results.size(); ++i)
                values->foamValues.argv[i] =
                        unpack(results[i], gen0Type(outputs[i], NULL));
        return values;
}

}

Foam
gen0DataWrapClosure(TForm map, Foam body)
{
        // A mapping with captured layout parameters must still expose the
        // actual typed ABI at a concrete B call site. Construct that entry
        // once with the closure, sharing its original environment. The common
        // unspecialized body remains a new C/D entry; no sidecar is passed.
        TForm variable = NULL;
        auto  inputs = Plan::components(map, false),
              outputs = Plan::components(map, true);
        for (TForm type : inputs)
                if (gen0Type(type, NULL) == FOAM_RepCell) {
                        type = tfDefineeType(type);
                        if (variable && !tfEqual(variable, type))
                                comsgFatal(
                                        NULL, ALDOR_E_ExplicitMsg,
                                        "Captured closure with independent runtime layouts is not implemented");
                        variable = type;
                }
        for (TForm type : outputs)
                if (gen0Type(type, NULL) == FOAM_RepCell) {
                        type = tfDefineeType(type);
                        if (variable && !tfEqual(variable, type))
                                comsgFatal(
                                        NULL, ALDOR_E_ExplicitMsg,
                                        "Captured closure results with independent runtime layouts are not implemented");
                        variable = type;
                }
        assert(variable && foamTag(body)==FOAM_Clos);
        Foam code = layoutCode(variable), result = gen0TempLocal(FOAM_Clos);
        AInt end = gen0NLabels()++;
        for (FoamTag carrier : gen0DataCallCarriers()) {
                auto physical = [&](TForm type) {
                        FoamTag tag = gen0Type(type, NULL);
                        return callCarrier(tag == FOAM_RepCell ? carrier : tag);
                };
                std::vector<FoamTag> args, rets;
                for (TForm type : inputs)
                        args.push_back(physical(type));
                for (TForm type : outputs)
                        rets.push_back(physical(type));
                Foam closure = gen0ProgClosEmpty();
                Foam prog = gen0ProgInitEmpty(strCopy("dataTypedEntry"), NULL);
                GenFoamState saved = gen0ProgSaveState(PT_ExFn);
                Foam         savedProg = gen0State->program;
                gen0State->program = prog;
                gen0ProgPushFormat(emptyFormatSlot);
                int n = args.size(), nr = rets.size(), aw = 0, rw = 0;
                StoRootVector<Foam> values;
                for (int i = 0; i < n; ++i) {
                        gen0AddParam(foamNewDecl(args[i], strCopy("value"),
                                                 emptyFormatSlot));
                        values.push_back(keep(cell(foamNewPar(i), args[i]),
                                              FOAM_RepCell));
                        aw += transportWords(args[i]);
                }
                for (FoamTag tag : rets)
                        rw += transportWords(tag);
                bool buffered = aw > n;
                storage(FOAM_BVal_DataBufferPrepare,
                        foamNewSInt(buffered ? aw : std::max(0, n - 2)));
                Foam slots[2] = {foamNewCast(FOAM_Word, foamNewSInt(0)),
                                 foamNewCast(FOAM_Word, foamNewSInt(0))};
                int  offset = 0;
                for (int i = 0; i < n; ++i) {
                        int words = transportWords(args[i]);
                        if (buffered)
                                writeCell(foamNewSInt(aw), foamNewSInt(offset),
                                          foamNewSInt(words),
                                          foamCopy(values[i]));
                        else if (i < 2)
                                slots[i] = low(foamCopy(values[i]));
                        else
                                put(foamNewSInt(n - 2), foamNewSInt(i - 2),
                                    low(foamCopy(values[i])));
                        offset += words;
                }
                Foam invoke = foamNew(
                        FOAM_OCall, 6, (AInt) FOAM_Word,
                        foamCopy(body->foamClos.prog), foamNewEnv(1),
                        foamNewCast(FOAM_Word, foamNewSInt(buffered ? aw : 0)),
                        slots[0], slots[1]);
                invoke = call(
                        FOAM_BVal_DataCall,
                        {foamNewCast(FOAM_Word, foamNewSInt(buffered ? aw : 0)),
                         foamNewSInt(n), invoke});
                Foam primary = keep(invoke, FOAM_Word);
                Foam returned = nr == 1 ? NULL : foamNewEmpty(FOAM_Values, nr);
                offset = 0;
                for (int i = 0; i < nr; ++i) {
                        int  words = transportWords(rets[i]);
                        Foam v = rw > nr ? readCell(foamNewSInt(rw),
                                                    foamNewSInt(offset),
                                                    foamNewSInt(words))
                                         : cell(i ? get(foamNewSInt(nr - 1),
                                                        foamNewSInt(i - 1))
                                                  : foamCopy(primary),
                                                FOAM_Word);
                        v = unpack(v, rets[i]);
                        if (nr == 1)
                                returned = v;
                        else
                                returned->foamValues.argv[i] = v;
                        offset += words;
                }
                emit(foamNewReturn(returned));
                AInt fmt = nr > 1 ? gen0MFmtNumberForSig(nr, rets.data())
                                  : emptyFormatSlot;
                gen0ProgFiniEmpty(prog, nr == 1 ? rets[0] : FOAM_NOp, fmt);
                foamOptInfo(prog) = inlInfoNew(NULL, prog, NULL, false);
                gen0ProgRestoreState(saved);
                gen0State->program = savedProg;
                AInt next = gen0NLabels()++;
                emit(foamNewIf(
                        ne(foamCopy(code),
                           foamNewSInt(gen0DataCarrierLayoutCode(carrier))),
                        next));
                emit(foamNewSet(foamCopy(result), closure));
                emit(foamNewGoto(end));
                emit(foamNewLabel(next));
        }
        emit(call(FOAM_BVal_Halt, {foamNewSInt(FOAM_Halt_BadDependentType)}));
        emit(foamNewLabel(end));
        return result;
}
AInt
gen0DataLayoutCode(TForm domain)
{
        FoamTag carrier = gen0Type(domain, NULL);
        // Description and supported call transport are separate capabilities.
        // In particular a reference or Box must not be relabelled as an integer.
        if (!tfDataCarrierSupported(carrier) &&
            !foamIsReferenceCarrier(carrier) && carrier != FOAM_Arb)
                return 0;
        return gen0DataCarrierLayoutCode(carrier);
}
Foam
gen0DataPublishType(AbSyn source, Foam value)
{
        if (genIsRuntime() || !tfSatDom(gen0AbType(source)))
                return value;
        // The expression already has its meaning. A publication query must
        // not intern a pre-extension domain form in the interactive Stab.
        TForm domain = tfNewAbSyn(TF_General, source);
        if (gen0Type(domain, NULL) == FOAM_RepCell)
                return value;
        AInt code = gen0DataLayoutCode(domain);
        if (!code) {
                comsgFatal(
                        source, ALDOR_E_ExplicitMsg,
                        "Unsupported DataType scalar layout at this type boundary");
        }
        // An erased Type interface proves the ordinary calling contract, not
        // that a previously published physical carrier was Generic Word.
        if (code == 1288 && tfIsType(tfDefineeType(gen0AbType(source))))
                code = -code; // Erased-Type preservation request, not a stored layout.
        return gen0BuiltinCCall(FOAM_Word, "domainWithLayout!", "runtime", 2,
                                value,
                                foamNewCast(FOAM_Word, foamNewSInt(code)));
}
void
gen0DataPrepareTypes(TForm declared, TForm actual, Foam *args, AbSyn apply)
{
        if (!tfIsMap(declared))
                return;
        for (int i = 0; i < tfMapArgc(declared); ++i)
                if (gen0DataControl(tfMapArgN(declared, i))) {
                        AbSyn source = tfMapSelectArg(actual, apply, i);
                        args[i] = gen0DataPublishType(source, args[i]);
                }
}
Foam
gen0DataCall(TForm declared, TForm actual, Foam closure, Foam *args,
             AbSyn apply)
{
        bool  controls = false;
        int   n = tfMapArgc(declared);
        TForm resultType = gen0AbContextType(apply);
        int   nr = tfIsMulti(resultType) ? tfMultiArgc(resultType) : 1;
        StoRootVector<TForm> inputTypes, outputTypes;
        for (int i = 0; i < nr; ++i)
                outputTypes.push_back(tfIsMulti(resultType)
                                              ? tfMultiArgN(resultType, i)
                                              : resultType);
        for (int i = 0; i < n; ++i)
                controls |= gen0DataControl(tfMapArgN(declared, i));
        if (!controls) {
                for (int i = 0; i < n; ++i)
                        inputTypes.push_back(gen0AbContextType(
                                tfMapSelectArg(actual, apply, i)));
                return typedCall(closure, args, apply, inputTypes, outputTypes);
        }
        struct LayoutScope {
                GenFoamState  state;
                gfDataLayout *saved;
                ~LayoutScope()
                {
                        state->dataLayouts = saved;
                }
        } layouts{gen0State, gen0State->dataLayouts};
        bool direct = foamTag(closure) == FOAM_Clos &&
                      foamTag(closure->foamClos.prog) == FOAM_Const;
        Foam program = direct ? foamCopy(closure->foamClos.prog) : NULL;
        Foam env =
                direct ? keep(foamCopy(closure->foamClos.env), FOAM_Env) : NULL;
        if (!direct)
                closure = keep(closure, FOAM_Clos);
        gen0DataPrepareTypes(declared, actual, args, apply);
        StoRootVector<Foam> cells;
        for (int i = 0; i < n; ++i) {
                AbSyn source = tfMapSelectArg(actual, apply, i);
                TForm inputType = gen0AbContextType(source);
                inputTypes.push_back(inputType);
                FoamTag tag = gen0Type(inputType, NULL);
                cells.push_back(keep(cell(args[i], tag), FOAM_RepCell));
        }
        // A type-valued operand can itself be an expression. When its layout
        // is needed, query the captured type object, never evaluate that
        // operand again through the dependent type expression.
        for (int i = 0; i < n; ++i)
                if (gen0DataControl(tfMapArgN(declared, i))) {
                        TForm domain =
                                tfFullFrAbSyn(gen0State->stab,
                                              tfMapSelectArg(actual, apply, i));
                        bool needed = false, known = false;
                        for (TForm type : inputTypes)
                                needed |=
                                        gen0Type(type, NULL) == FOAM_RepCell &&
                                        tfEqual(tfDefineeType(type), domain);
                        for (TForm type : outputTypes)
                                needed |=
                                        gen0Type(type, NULL) == FOAM_RepCell &&
                                        tfEqual(tfDefineeType(type), domain);
                        for (gfDataLayout *p = gen0State->dataLayouts; p;
                             p = p->next)
                                known |= tfEqual(p->type, domain);
                        if (needed && !known) {
                                Foam code =
                                        queryLayout(low(foamCopy(cells[i])));
                                gfDataLayout *p = (gfDataLayout *) stoAlloc(
                                        OB_Other, sizeof(gfDataLayout));
                                p->type = domain;
                                p->code = code;
                                p->next = gen0State->dataLayouts;
                                gen0State->dataLayouts = p;
                        }
                }
        std::vector<int> order = Plan::argumentOrder(declared), positions(n);
        for (int i = 0; i < n; ++i)
                positions[order[i]] = i;
        Plan input(inputTypes, order), output(outputTypes);
        // A lazy getter may initialize code which makes another C/D call.
        // Resolve it while the arguments are still captured in local cells,
        // before publishing anything in the shared transfer area.
        emit(foamNewEEnsure(direct ? foamCopy(env)
                                   : foamNewCEnv(foamCopy(closure))));
        Foam mode = gen0TempLocal(FOAM_Word),
             slots[2] = {gen0TempLocal(FOAM_Word), gen0TempLocal(FOAM_Word)};
        for (Foam slot : slots)
                emit(foamNewSet(foamCopy(slot),
                                foamNewCast(FOAM_Word, foamNewSInt(0))));
        branch(
                foamCopy(input.wide),
                [&] {
                        storage(FOAM_BVal_DataBufferPrepare,
                                foamCopy(input.extent));
                        for (int i = 0; i < n; ++i)
                                writeCell(foamCopy(input.extent),
                                          foamCopy(input.offsets[i]),
                                          foamCopy(input.widths[i]),
                                          foamCopy(cells[i]));
                        emit(foamNewSet(foamCopy(mode),
                                        foamNewCast(FOAM_Word,
                                                    foamCopy(input.extent))));
                },
                [&] {
                        storage(FOAM_BVal_DataBufferPrepare,
                                foamNewSInt(std::max(0, n - 2)));
                        for (int i = 0; i < n; ++i) {
                                int p = positions[i];
                                if (p < 2)
                                        emit(foamNewSet(
                                                foamCopy(slots[p]),
                                                low(foamCopy(cells[i]))));
                                else
                                        put(foamNewSInt(n - 2),
                                            foamNewSInt(p - 2),
                                            low(foamCopy(cells[i])));
                        }
                        emit(foamNewSet(
                                foamCopy(mode),
                                foamNewCast(FOAM_Word, foamNewSInt(0))));
                });
        Foam invoke;
        if (direct)
                invoke = foamNew(FOAM_OCall, 6, (AInt) FOAM_Word, program, env,
                                 mode, slots[0], slots[1]);
        else {
                Foam *av;
                invoke = gen0CCallFrFoam(FOAM_Word, closure, 3, &av);
                av[0] = mode;
                av[1] = slots[0];
                av[2] = slots[1];
        }
        invoke = call(FOAM_BVal_DataCall,
                      {foamCopy(mode), foamNewSInt(n), invoke});
        Foam     primary = keep(invoke, FOAM_Word);
        FoamList prefix = cdr(gen0State->lines);
        auto     tailCandidate = [&](Foam value) {
                if (gen0State->dataEntry &&
                    tfEqual(tfMapRet(gen0State->type), resultType)) {
                        gfDataTail *p = (gfDataTail *) stoAlloc(
                                OB_Other, sizeof(gfDataTail));
                        p->primary = foamCopy(invoke);
                        p->value = value;
                        p->prefix = prefix;
                        p->after = gen0State->lines;
                        gen0State->dataTail = p;
                }
                return value;
        };
        if (!nr)
                return tailCandidate(NULL);
        Foam values = nr == 1 ? NULL : foamNewEmpty(FOAM_Values, nr);
        for (int i = 0; i < nr; ++i) {
                Foam result = gen0TempLocal(FOAM_RepCell);
                branch(
                        foamCopy(output.wide),
                        [&] {
                                emit(foamNewSet(
                                        foamCopy(result),
                                        readCell(foamCopy(output.extent),
                                                 foamCopy(output.offsets[i]),
                                                 foamCopy(output.widths[i]))));
                        },
                        [&] {
                                Foam word = i ? get(foamNewSInt(nr - 1),
                                                    foamNewSInt(i - 1))
                                              : foamCopy(primary);
                                emit(foamNewSet(foamCopy(result),
                                                cell(word, FOAM_Word)));
                        });
                result = unpack(result, gen0Type(outputTypes[i], NULL));
                if (nr == 1)
                        return tailCandidate(result);
                values->foamValues.argv[i] = result;
        }
        return tailCandidate(values);
}
