/*****************************************************************************
 *
 * of_coalesce.h: General carry-connected bit-vector canonicalization.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// General carry-connected bit-vector canonicalization.
// Copyright (C) 2026 Stephen M. Watt. Apache-2.0; see legal/LICENSE.
#ifndef ALDOR_OF_COALESCE_H
#define ALDOR_OF_COALESCE_H
#include "foam.h"
extern bool coalesceUnit(Foam, const aldor::scalar::Target &);
extern bool coalesceProg(Foam, Foam *, const aldor::scalar::Target &);
#endif
