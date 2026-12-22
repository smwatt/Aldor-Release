/*****************************************************************************
 *
 * foamrepr.cpp: Shared carrier-codec metadata for compiler lowering.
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
 * One carrier-codec policy for source lowering and representation-aware
 * optimization. Encodings, widths and effects remain in their shared owners.
 */
#include "foamrepr.h"
#include "foamop.h"
#define FOAM_BOX_NO_LEGACY_TYPE_ALIAS 1
#include "foam_box.h"
#undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS

namespace {
struct Codec {
        FoamTag     carrier, argument;
        FoamBValTag adapt, extract;
};
// Selection by complete natural carrier, not observed runtime payload width.
// Word is the existing ordinary Type convention and preserves its identity.
const Codec codecs[] = {
        {FOAM_Bool, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Char, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Byte, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_HInt, FOAM_Bits32, FOAM_BVal_BoxInt32, FOAM_BVal_UnboxInt32},
        {FOAM_SInt, FOAM_Bits64, FOAM_BVal_BoxInt64, FOAM_BVal_UnboxInt64},
        {FOAM_SFlo, FOAM_SFlo, FOAM_BVal_BoxFlo32, FOAM_BVal_UnboxFlo32},
        {FOAM_DFlo, FOAM_DFlo, FOAM_BVal_BoxFlo64, FOAM_BVal_UnboxFlo64},
        {FOAM_Bits1, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits2, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits4, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits8, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits16, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits32, FOAM_Bits32, FOAM_BVal_BoxBits32, FOAM_BVal_UnboxBits32},
        {FOAM_Bits64, FOAM_Bits64, FOAM_BVal_BoxBits64, FOAM_BVal_UnboxBits64},
        {FOAM_Bits128, FOAM_Bits128, FOAM_BVal_BoxBits128,
         FOAM_BVal_UnboxBits128}};
Foam
cast(FoamTag type, Foam value, FoamTag from)
{
        return type == from ? value : foamNewCast(type, value);
}
Foam
invoke(FoamOp op, Foam value)
{
        return foamNew(FOAM_BCall, 2, (AInt) op, value);
}
const Codec *
codec(FoamTag carrier)
{
        for (const auto &entry : codecs)
                if (entry.carrier == carrier)
                        return &entry;
        return nullptr;
}
}

bool
foamGenericIntegerEncodingInfo(FoamTag                      carrier,
                               const aldor::scalar::Target &target,
                               FoamBoxIntegerEncoding      *out)
{
        const Codec *entry = codec(carrier);
        if (!entry)
                return false;
        unsigned primary;
        if (entry->adapt == FOAM_BVal_BoxInt32)
                primary = FOAM_BOX_IDATA;
        else if (entry->adapt == FOAM_BVal_BoxBits32)
                primary = FOAM_BOX_UDATA;
        else
                return false;
        // Reuse both the actual adaptation route and the primitive's valid
        // range. Equal-width Word, reference and legacy codecs prove neither.
        // Opaque Bool has no intrinsic integer width. Its legacy/foreign
        // payloads need a separate canonicality proof, not a one-bit assumption.
        const unsigned bits = foamIntrinsicWidth(carrier);
        AInt           payload;
        if (!foamRepresentationParameter(FOAM_BVal_SFixBits, target, payload))
                return false;
        return foamBoxIntegerEncodingInfo(target.boxWidth,
                                          target.boxRepresentation, primary,
                                          bits, out) != 0;
}

bool
foamGenericPrimaryImageInfo(FoamTag                      carrier,
                            const aldor::scalar::Target &target,
                            FoamBoxPrimaryImage         *out)
{
        if (!out)
                return false;
        FoamBoxIntegerEncoding integer;
        unsigned               classes;
        if (foamGenericIntegerEncodingInfo(carrier, target, &integer))
                classes = integer.primaryClasses;
        else {
                const Codec *entry = codec(carrier);
                if (!entry || entry->adapt != FOAM_BVal_BoxFlo32)
                        return false;
                // Reuse the native target admission, without interpreting the
                // reduced BoxFlo precision as the legacy binary32 value width.
                AInt              precision;
                FoamBoxParameters parameters;
                if (!foamRepresentationParameter(FOAM_BVal_SFloBits, target,
                                                 precision) ||
                    !foamBoxParameters(target.boxWidth,
                                       target.boxRepresentation, &parameters) ||
                    foamIntrinsicWidth(carrier) != parameters.specialDataBits)
                        return false;
                // The selected runtime codec copies binary32 bits into the
                // existing SData encoder. Its secondary code does not affect
                // the primary image; this is no numerical or identity proof.
                classes = 1u << FOAM_BOX_SDATA;
        }
        const FoamBoxPrimaryImage image = {target.boxWidth,
                                           target.boxRepresentation, classes};
        *out = image;
        return true;
}

Foam
foamGenericAdapt(FoamTag carrier, Foam value, bool extract)
{
        if (carrier == FOAM_Word)
                return value;
        // An existing Box carries its complete encoding/managed identity.
        // Adaptation transports that word; it does not box the Box again.
        if (carrier == FOAM_Box)
                return foamNewCast(extract ? FOAM_Box : FOAM_Word, value);
        if (foamIsReferenceCarrier(carrier))
                return foamNewCast(extract ? carrier : FOAM_Word, value);
        const Codec *entry = codec(carrier);
        if (!entry)
                return NULL;
        if (!extract) {
                // HInt is signed, while a raw fixed-bit widening zero extends.
                // Preserve its mathematical sign before the Int32 codec.
                if (carrier == FOAM_HInt)
                        value = foamNewCast(FOAM_SInt, value);
                value = cast(entry->argument, value,
                             carrier == FOAM_HInt ? FOAM_SInt : carrier);
                return foamNewCast(FOAM_Word, invoke(entry->adapt, value));
        }
        value = invoke(entry->extract, foamNewCast(FOAM_Box, value));
        if (carrier == FOAM_HInt) {
                // UnboxInt32 returns its Bits32 image. Establish the signed
                // value explicitly before the legacy HInt type assertion;
                // hosted casts do not perform a C signed narrowing conversion.
                static const FoamOp signedWiden = [] {
                        FoamOp op = 0;
                        if (!foamOpFromName("Int32ToInt64", op))
                                bug("missing signed Generic transport conversion");
                        return op;
                }();
                value = invoke(signedWiden, value);
                return foamNewCast(FOAM_HInt, foamNewCast(FOAM_SInt, value));
        }
        if (carrier == FOAM_Char)
                return invoke(FOAM_BVal_CharNum, foamNewCast(FOAM_SInt, value));
        return cast(carrier, value, entry->argument);
}
