/*****************************************************************************
 *
 * of_peep.h: Foam peep-hole optimizations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

#ifndef _OF_PEEP_H_
#define _OF_PEEP_H_

#include "axlobs.h"
#include "foamscalarsem.h"

// B41.3: a supplied context selects typed constant controls, not new algebra.
extern Foam peepUnit    (Foam,bool,const aldor::scalar::Target * = nullptr);
extern Foam peepProg    (Foam,bool,const aldor::scalar::Target * = nullptr);

#endif /* !_OF_PEEP_H_ */










