/*****************************************************************************
 *
 * of_emerg.h: Local environment merging.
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

#ifndef _OF_EMERG_H_
#define _OF_EMERG_H_

# include "axlobs.h"

extern  void            emPromoteUnit   (Foam);
extern  void            emMergeUnit     (Foam);
extern  void            emSetNoAlias    (void);
#endif /* !_OF_EMERG_H_ */
