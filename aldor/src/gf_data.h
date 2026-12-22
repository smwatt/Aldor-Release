/*****************************************************************************
 *
 * gf_data.h: Representation-dependent internal Aldor call lowering.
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
#ifndef GF_DATA_H
#define GF_DATA_H
#include "axlobs.h"
#include <vector>
extern const std::vector<FoamTag> &gen0DataCallCarriers();
extern bool                        gen0DataMap(TForm);
extern bool                        gen0DataValue(TForm);
extern bool                        gen0DataStoredValue(TForm);
extern bool                        gen0DataTypedMap(TForm);
extern bool                        gen0DataControl(TForm);
extern void                        gen0DataDecode(TForm);
extern Foam                        gen0DataReturn(Foam);
extern Foam gen0DataCall(TForm, TForm, Foam, Foam *, AbSyn);
extern Foam gen0DataWrapClosure(TForm, Foam);
extern Foam gen0DataPublishType(AbSyn, Foam);
extern AInt gen0DataLayoutCode(TForm);
extern AInt gen0DataCarrierLayoutCode(FoamTag);
extern Foam gen0DataRuntimeLayout(TForm);
extern Foam gen0DataPack(Foam, FoamTag);
extern Foam gen0DataUnpack(Foam, FoamTag);
extern void gen0DataPrepareTypes(TForm, TForm, Foam *, AbSyn);
#endif
