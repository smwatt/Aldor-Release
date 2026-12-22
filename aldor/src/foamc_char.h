/*****************************************************************************
 *
 * foamc_char.h: Unicode scalar interpretation of Bits32, not legacy byte
 * Char.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Unicode scalar interpretation of Bits32, not legacy byte Char. */
#ifndef ALDOR_FOAMC_CHAR_INLINE_H
#define ALDOR_FOAMC_CHAR_INLINE_H
#include "foamc_core.h"
#include <stdint.h>
static inline int
foamc_char32_valid(uint32_t x)
{
        return x <= UINT32_C(0x10ffff) &&
               (x < UINT32_C(0xd800) || x > UINT32_C(0xdfff));
}
static inline foamc_status
foamc_char32_next(uint32_t x, uint32_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_char32_valid(x) || x == UINT32_C(0x10ffff))
                return FOAMC_BAD_ARGUMENT;
        *out = x == UINT32_C(0xd7ff) ? UINT32_C(0xe000) : x + 1;
        return FOAMC_OK;
}
static inline foamc_status
foamc_char32_prev(uint32_t x, uint32_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_char32_valid(x) || !x)
                return FOAMC_BAD_ARGUMENT;
        *out = x == UINT32_C(0xe000) ? UINT32_C(0xd7ff) : x - 1;
        return FOAMC_OK;
}
#endif
