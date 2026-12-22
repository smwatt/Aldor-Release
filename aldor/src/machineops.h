/*****************************************************************************
 *
 * machineops.h: Shared machine arithmetic; C99 and C++20, independent of
 * FOAM and its ABI.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Shared machine arithmetic; C99 and C++20, independent of FOAM and its ABI.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 */
#ifndef ALDOR_MACHINEOPS_H
#define ALDOR_MACHINEOPS_H
#include "platform.h"
#include <stdint.h>
#if CC_HAS_ARM_RBIT64
#include <arm_acle.h>
#endif

/* These counts are total: zero has 64 leading/trailing zero bits. */
static inline unsigned
machine_clz64(uint64_t x)
{
#if CC_HAS_COUNT64
        return x ? (unsigned) __builtin_clzll((unsigned long long) x) : 64;
#else
        unsigned n = 0;
        uint64_t bit = UINT64_C(1) << 63;
        if (!x)
                return 64;
        while (!(x & bit)) {
                bit >>= 1;
                ++n;
        }
        return n;
#endif
}
static inline unsigned
machine_ctz64(uint64_t x)
{
#if CC_HAS_COUNT64
        return x ? (unsigned) __builtin_ctzll((unsigned long long) x) : 64;
#else
        unsigned n = 0;
        if (!x)
                return 64;
        while (!(x & 1)) {
                x >>= 1;
                ++n;
        }
        return n;
#endif
}
static inline unsigned
machine_popcount64(uint64_t x)
{
#if CC_HAS_POPCOUNT64
        return (unsigned) __builtin_popcountll((unsigned long long) x);
#else
        /* Fixed-work portable arithmetic, including targets without POPCNT/Zbb. */
        x -= (x >> 1) & UINT64_C(0x5555555555555555);
        x = (x & UINT64_C(0x3333333333333333)) +
            ((x >> 2) & UINT64_C(0x3333333333333333));
        x = (x + (x >> 4)) & UINT64_C(0x0f0f0f0f0f0f0f0f);
        x += x >> 8;
        x += x >> 16;
        x += x >> 32;
        return (unsigned) (x & 127);
#endif
}
static inline uint64_t
machine_bswap64(uint64_t x)
{
#if CC_HAS_BSWAP64
        return (uint64_t) __builtin_bswap64((unsigned long long) x);
#else
        x = ((x >> 8) & UINT64_C(0x00ff00ff00ff00ff)) |
            ((x & UINT64_C(0x00ff00ff00ff00ff)) << 8);
        x = ((x >> 16) & UINT64_C(0x0000ffff0000ffff)) |
            ((x & UINT64_C(0x0000ffff0000ffff)) << 16);
        return (x >> 32) | (x << 32);
#endif
}
static inline uint64_t
machine_reverse64(uint64_t x)
{
#if CC_HAS_BITREVERSE64
        return __builtin_bitreverse64(x);
#elif CC_HAS_ARM_RBIT64
        return __rbitll(x);
#else
        x = ((x >> 1) & UINT64_C(0x5555555555555555)) |
            ((x & UINT64_C(0x5555555555555555)) << 1);
        x = ((x >> 2) & UINT64_C(0x3333333333333333)) |
            ((x & UINT64_C(0x3333333333333333)) << 2);
        x = ((x >> 4) & UINT64_C(0x0f0f0f0f0f0f0f0f)) |
            ((x & UINT64_C(0x0f0f0f0f0f0f0f0f)) << 4);
        return machine_bswap64(x);
#endif
}
static inline uint64_t
machine_compress64(uint64_t x, uint64_t mask)
{
#if CC_HAS_BMI2_64
        return (uint64_t) __builtin_ia32_pext_di((unsigned long long) x,
                                                 (unsigned long long) mask);
#else
        uint64_t out = 0, bit = 1;
        while (mask) {
                uint64_t selected = mask & (UINT64_C(0) - mask);
                if (x & selected)
                        out |= bit;
                mask &= mask - 1;
                bit <<= 1;
        }
        return out;
#endif
}
static inline uint64_t
machine_expand64(uint64_t x, uint64_t mask)
{
#if CC_HAS_BMI2_64
        return (uint64_t) __builtin_ia32_pdep_di((unsigned long long) x,
                                                 (unsigned long long) mask);
#else
        uint64_t out = 0;
        while (mask) {
                uint64_t selected = mask & (UINT64_C(0) - mask);
                if (x & 1)
                        out |= selected;
                mask &= mask - 1;
                x >>= 1;
        }
        return out;
#endif
}
/* Exact unsigned product, low return and high output. No representation ABI.
 * Keep the former direct FOAM expression at O0; avoid an extra helper call. */
static inline AlwaysInlinePlease uint64_t
machine_mul64(uint64_t a, uint64_t b, uint64_t *high)
{
#if CC_HAS_UINT128
        __extension__ typedef unsigned __int128 wide;
        wide                                    p = (wide) a * b;
        *high = (uint64_t) (p >> 64);
        return (uint64_t) p;
#else
        const uint64_t mask = UINT32_MAX;
        uint64_t       a0 = a & mask, a1 = a >> 32, b0 = b & mask, b1 = b >> 32;
        uint64_t p00 = a0 * b0, p01 = a0 * b1, p10 = a1 * b0, p11 = a1 * b1;
        uint64_t middle = (p00 >> 32) + (p01 & mask) + (p10 & mask);
        *high = p11 + (p01 >> 32) + (p10 >> 32) + (middle >> 32);
        return (p00 & mask) | (middle << 32);
#endif
}
/* Divide (hi:lo) by d, with d!=0 and hi<d. Callers own error handling.
 * x86-64 DIVQ is baseline, unlike optional BMI/ADX facilities. Both inputs
 * are read before either output is written; divisor may share an equal input.
 */
static inline uint64_t
machine_divstep64(uint64_t hi, uint64_t lo, uint64_t d, uint64_t *remainder)
{
#if CC_HAS_X86_DIVQ
        __asm__("divq %2" : "+a"(lo), "+d"(hi) : "r"(d) : "cc");
        *remainder = hi;
        return lo;
#else
        const uint64_t base = UINT64_C(1) << 32, halfmask = UINT32_MAX;
        uint64_t       n, q1, q0, rhat, vn, v1, v0, nhi, nlo, n1, n0, n21;
        unsigned       s;
        if (d <= UINT32_MAX) {
                n = (hi << 32) | (lo >> 32);
                q1 = n / d;
                rhat = n % d;
                n = (rhat << 32) | (lo & halfmask);
                q0 = n / d;
                *remainder = n % d;
                return (q1 << 32) | q0;
        }
        /* Two half-quotient corrections, shared with the former FOAM kernel. */
        s = machine_clz64(d);
        vn = d << s;
        v1 = vn >> 32;
        v0 = vn & halfmask;
        nhi = s ? ((hi << s) | (lo >> (64 - s))) : hi;
        nlo = lo << s;
        n1 = nlo >> 32;
        n0 = nlo & halfmask;
        q1 = nhi / v1;
        rhat = nhi % v1;
        if (q1 >= base || q1 * v0 > ((rhat << 32) | n1)) {
                --q1;
                rhat += v1;
                if (rhat < base &&
                    (q1 >= base || q1 * v0 > ((rhat << 32) | n1)))
                        --q1;
        }
        n21 = ((nhi << 32) | n1) - q1 * vn;
        q0 = n21 / v1;
        rhat = n21 % v1;
        if (q0 >= base || q0 * v0 > ((rhat << 32) | n0)) {
                --q0;
                rhat += v1;
                if (rhat < base &&
                    (q0 >= base || q0 * v0 > ((rhat << 32) | n0)))
                        --q0;
        }
        *remainder = (((n21 << 32) | n0) - q0 * vn) >> s;
        return (q1 << 32) | q0;
#endif
}
#endif
