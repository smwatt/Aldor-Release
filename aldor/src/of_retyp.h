/*****************************************************************************
 *
 * of_retyp.h: Foam Retyping And Cast Remotion.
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

#ifndef _OF_RETYPE_H
#define _OF_RETYPE_H

#include "foam.h"

/* Existing legacy promotion join; callers must separately establish that
 * a conversion preserves the required representation/semantics. */
FoamTag retypeTypeJoin(FoamTag, FoamTag);

void    retypeUnit      (Foam);

#endif /* _OF_RETYPE_H */
