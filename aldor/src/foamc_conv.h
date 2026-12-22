/*****************************************************************************
 *
 * foamc_conv.h: Representation-only and saturating signed/unsigned
 * interpretations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Representation-only and saturating signed/unsigned interpretations.
 * Numeric Flo/Int conversions remain out of line to enforce exact rounding.
 */
#ifndef ALDOR_FOAMC_CONVERSION_INLINE_H
#define ALDOR_FOAMC_CONVERSION_INLINE_H
#include "foamc_core.h"
#include <stdint.h>
static inline uint32_t
foamc_i32_to_nat_sat(uint32_t x)
{
        return (x & UINT32_C(0x80000000)) ? 0 : x;
}
static inline uint64_t
foamc_i64_to_nat_sat(uint64_t x)
{
        return (x & UINT64_C(0x8000000000000000)) ? 0 : x;
}
static inline uint32_t
foamc_n32_to_int_sat(uint32_t x)
{
        return x & UINT32_C(0x80000000) ? UINT32_C(0x7fffffff) : x;
}
static inline uint64_t
foamc_n64_to_int_sat(uint64_t x)
{
        return x & UINT64_C(0x8000000000000000) ? UINT64_C(0x7fffffffffffffff)
                                                : x;
}
static inline uint64_t
foamc_b64_zext(uint64_t x, unsigned w)
{
        return w == 64 ? x : x & ((UINT64_C(1) << w) - 1);
}
static inline uint64_t
foamc_b64_sext(uint64_t x, unsigned w)
{
        if (w == 64)
                return x;
        uint64_t m = (UINT64_C(1) << w) - 1;
        x &= m;
        return x & (UINT64_C(1) << (w - 1)) ? x | ~m : x;
}
#endif
