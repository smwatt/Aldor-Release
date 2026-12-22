/*****************************************************************************
 *
 * of_selftail.h: FOAM self-tail elimination; internal compiler API, not a
 * generated-code ABI.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* FOAM self-tail elimination; internal compiler API, not a generated-code ABI. */
#ifndef OF_SELFTAIL_H
#define OF_SELFTAIL_H
#include "axlobs.h"

/* Observer is compile-time only; statement indices refer to the input Seq. */
typedef void (*SelfTailObserver)(void *, AInt, AInt, const char *);
extern void selfTailUnit(Foam, SelfTailObserver = nullptr, void * = nullptr);
#endif
