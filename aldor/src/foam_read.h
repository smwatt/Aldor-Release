/*****************************************************************************
 *
 * foam_read.h: Dual-syntax textual FOAM input.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/*
 * Dual-syntax textual FOAM input.
 * See D017 in dev/decisions.md for the first-character dispatch contract.
 */
#ifndef ALDOR_FOAM_READ_H
#define ALDOR_FOAM_READ_H

#include "foam.h"

extern Foam foamRdText(FILE *source, FileName *name, int *line);

#endif
