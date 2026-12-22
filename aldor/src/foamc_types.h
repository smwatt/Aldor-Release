/*****************************************************************************
 *
 * foamc_types.h: Shared scalar storage ABI declarations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Shared scalar storage ABI. Copyright (C) 2026 Stephen M. Watt.
 * See legal/LICENSE. FiBits128 retains its existing low/high by-value layout. */
#ifndef ALDOR_FOAMC_TYPES_H
#define ALDOR_FOAMC_TYPES_H
#include <stdint.h>
typedef uint8_t  FiBits1;
typedef uint8_t  FiBits2;
typedef uint8_t  FiBits4;
typedef uint8_t  FiBits8;
typedef uint16_t FiBits16;
typedef uint32_t FiBits32;
typedef uint64_t FiBits64;
typedef struct {
        uint64_t lo, hi;
} FiBits128;
/* Shared result codes for FloN_Classify across all backends. */
typedef enum {
        FOAMC_FLOAT_CLASS_ZERO = 0,
        FOAMC_FLOAT_CLASS_SUBNORMAL = 1,
        FOAMC_FLOAT_CLASS_NORMAL = 2,
        FOAMC_FLOAT_CLASS_INFINITY = 3,
        FOAMC_FLOAT_CLASS_NAN = 4
} foamc_float_class_code;
#endif
