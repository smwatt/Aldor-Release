/*****************************************************************************
 *
 * foamopt.h: optimisations for various platforms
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

#ifndef _FOAMOPT_H_
#define _FOAMOPT_H_

#ifdef __cplusplus
extern "C" {
#endif
 
/* Machine arithmetic is shared by the implementations through machineops.h. */
extern void fiWordTimesDouble  _of_((FiWord, FiWord, FiWord *, FiWord *));
extern void fiWordDivideDouble _of_((FiWord, FiWord, FiWord,
                                     FiWord *, FiWord *, FiWord *));

extern void fiWordPlusStep  _of_((FiWord, FiWord, FiWord,
                                  FiWord *, FiWord *));
extern void fiWordTimesStep _of_((FiWord, FiWord, FiWord, FiWord,
                                  FiWord *, FiWord *));
#ifdef __cplusplus
}
#endif

#endif /*!_FOAMOPT_H_*/
