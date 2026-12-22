/*****************************************************************************
 *
 * foamrepr.h: Natural-carrier adaptation and Generic encoding metadata.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#ifndef FOAMREPR_H
#define FOAMREPR_H
#include "foam.h"
/* Natural carrier to/from typed Word transport. Successful adaptation owns
 * value; unsupported carriers return NULL without taking ownership. This is
 * an IR transformation, with effects supplied by the existing Builtin registry.
 * A codec is not a nominal-type or BoxType class proof. */
extern Foam foamGenericAdapt(FoamTag carrier, Foam value, bool extract);
struct FoamBoxIntegerEncoding;
/* Native image of all valid primitive values under the codec selected above.
 * False means unknown/unsupported and leaves out unchanged. This does not prove
 * arbitrary IR validity, nominal BoxType membership or owner-liveness facts. */
extern bool foamGenericIntegerEncodingInfo(FoamTag                      carrier,
                                           const aldor::scalar::Target &target,
                                           FoamBoxIntegerEncoding      *out);
/* Complete primary-class image of successful Generic encoding for valid
 * primitive inputs on the explicit native target. This class-only fact does
 * not prove totality, losslessness, allocation freedom or nominal membership.
 * False means unknown/unsupported and leaves out unchanged. */
struct FoamBoxPrimaryImage {
        unsigned carrierBits;
        unsigned representation;
        unsigned primaryClasses;
};
extern bool foamGenericPrimaryImageInfo(FoamTag                      carrier,
                                        const aldor::scalar::Target &target,
                                        FoamBoxPrimaryImage         *out);
#endif
