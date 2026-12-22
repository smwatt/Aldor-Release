/*****************************************************************************
 *
 * foamc_bits.h: Portable BitsN fast paths: C99 / C++20. Neither opcode
 * numbers nor FOAM types.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Portable BitsN fast paths: C99 / C++20. Neither opcode numbers nor FOAM types.
 * Non-computational widths still have bit-vector operations.
 * Field insertion/extraction and PEXT/PDEP remain out of line, because
 * their width-dependent loops rarely benefit from textually inlined copies.
 */
#ifndef ALDOR_FOAMC_BITS_INLINE_H
#define ALDOR_FOAMC_BITS_INLINE_H
#include "foamc_core.h"
#include <stdbool.h>
#include <stdint.h>

#if CC_HAS_UINT128
/* Private computation type, never a carrier or calling-convention change. */
__extension__ typedef unsigned __int128 foamc_native128;
#endif

/* Explicitly avoid shift-by-64 even with width supplied at runtime. */
static inline uint64_t
foamc_bword_mask(unsigned w)
{
        return w == 64 ? UINT64_MAX : (UINT64_MAX >> (64u - w));
}
/* Typed carry operations. Widths below 64 use an exact wider unsigned
 * computation. The 64-bit path has a single-bit input/output contract; it is
 * deliberately separate from full-word Chain64 AddStep/SubStep.
 *
 * The native spelling is a backend choice, not another arithmetic contract.
 * ARM64 GCC's widened addition retains the full 65-bit mathematical sum and
 * avoids its expensive intrinsic overflow-OR path. GCC subtraction prefers
 * the explicit OR of mutually exclusive borrows. Clang's carry intrinsics
 * benefit from a Boolean local (the public FiBits1 ABI remains uint8_t).
 * B50-P2.2 native_probe.py records the independent native controls/timings.
 * Do not apply these GCC choices to unmeasured targets or to full-word cin. */
static inline foamc_word_pair
foamc_bword_addcarry(uint8_t cin, uint64_t a, uint64_t b, unsigned w)
{
        foamc_word_pair r;
        bool            c = (cin & 1u) != 0;
        if (w < 64) {
                uint64_t mask = foamc_bword_mask(w),
                         sum = (a & mask) + (b & mask) + c;
                r.low = sum & mask;
                r.high = sum >> w;
                return r;
        }
#if defined(CC_GCC) && defined(HW_ARM64) && CC_HAS_UINT128
        {
                foamc_native128 sum = (foamc_native128) a + b + c;
                r.low = (uint64_t) sum;
                r.high = (uint64_t) (sum >> 64);
        }
#elif CC_HAS_CARRY64
        {
                unsigned long long carry;
                r.low = __builtin_addcll(a, b, c, &carry);
                r.high = carry;
        }
#else
        {
                uint64_t sum = a + b;
                r.low = sum + c;
                r.high = (sum < a) | (r.low < sum);
        }
#endif
        return r;
}
static inline foamc_word_pair
foamc_bword_subborrow(uint8_t bin, uint64_t a, uint64_t b, unsigned w)
{
        foamc_word_pair r;
        bool            c = (bin & 1u) != 0;
        if (w < 64) {
                uint64_t mask = foamc_bword_mask(w), x = a & mask,
                         need = (b & mask) + c;
                r.low = (x - need) & mask;
                r.high = x < need;
                return r;
        }
#if CC_HAS_CARRY64 && !(defined(CC_GCC) && defined(HW_ARM64))
        {
                unsigned long long borrow;
                r.low = __builtin_subcll(a, b, c, &borrow);
                r.high = borrow;
        }
#else
        {
                uint64_t difference = a - b;
                r.low = difference - c;
                r.high = (a < b) | (difference < c);
        }
#endif
        return r;
}
static inline foamc_bits128
foamc_b128_addcarry(uint8_t cin, foamc_bits128 a, foamc_bits128 b,
                    uint8_t *cout)
{
#if defined(CC_GCC) && defined(HW_ARM64) && CC_HAS_UINT128
        /* A wide FOAM operation is allowed to stay wide here. Overflow of the
     * first sum and of adding cin cannot both occur when cin is a bit. */
        foamc_native128 x =
                (foamc_native128) a.lo | ((foamc_native128) a.hi << 64);
        foamc_native128 y =
                (foamc_native128) b.lo | ((foamc_native128) b.hi << 64);
        foamc_native128 sum = x + y, value = sum + (cin & 1u);
        foamc_bits128   result = {(uint64_t) value, (uint64_t) (value >> 64)};
        *cout = (uint8_t) ((sum < x) | (value < sum));
        return result;
#else
        foamc_word_pair lo = foamc_bword_addcarry(cin, a.lo, b.lo, 64);
        foamc_word_pair hi =
                foamc_bword_addcarry((uint8_t) lo.high, a.hi, b.hi, 64);
        foamc_bits128 result = {lo.low, hi.low};
        *cout = (uint8_t) hi.high;
        return result;
#endif
}
static inline foamc_bits128
foamc_b128_subborrow(uint8_t bin, foamc_bits128 a, foamc_bits128 b,
                     uint8_t *bout)
{
#if defined(CC_GCC) && defined(HW_ARM64) && CC_HAS_UINT128
        foamc_native128 x =
                (foamc_native128) a.lo | ((foamc_native128) a.hi << 64);
        foamc_native128 y =
                (foamc_native128) b.lo | ((foamc_native128) b.hi << 64);
        foamc_native128 difference = x - y, c = bin & 1u,
                        value = difference - c;
        foamc_bits128   result = {(uint64_t) value, (uint64_t) (value >> 64)};
        *bout = (uint8_t) ((x < y) | (difference < c));
        return result;
#else
        foamc_word_pair lo = foamc_bword_subborrow(bin, a.lo, b.lo, 64);
        foamc_word_pair hi =
                foamc_bword_subborrow((uint8_t) lo.high, a.hi, b.hi, 64);
        foamc_bits128 result = {lo.low, hi.low};
        *bout = (uint8_t) hi.high;
        return result;
#endif
}
/* Widening-only sign/zero extension, used by typed conversion wrappers.
 * Source and destination are validated registry widths with source<destination.
 * Unsigned shifts preserve bit patterns without signed overflow or shift-by-64.
 */
static inline foamc_bits128
foamc_bits_extend(foamc_bits128 a, unsigned source, unsigned destination,
                  int sign)
{
        uint64_t      mask = foamc_bword_mask(source);
        foamc_bits128 r = {a.lo & mask, 0};
        if (sign && ((r.lo >> (source - 1)) & 1u)) {
                r.lo |= ~mask;
                r.hi = UINT64_MAX;
        }
        if (destination <= 64) {
                r.lo &= foamc_bword_mask(destination);
                r.hi = 0;
        }
        return r;
}
static inline uint64_t
foamc_bword_not(uint64_t a, unsigned w)
{
        return (~a) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_and(uint64_t a, uint64_t b, unsigned w)
{
        return (a & b) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_or(uint64_t a, uint64_t b, unsigned w)
{
        return (a | b) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_xor(uint64_t a, uint64_t b, unsigned w)
{
        return (a ^ b) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_andnot(uint64_t a, uint64_t b, unsigned w)
{
        return (a & ~b) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_ornot(uint64_t a, uint64_t b, unsigned w)
{
        return (a | ~b) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_nand(uint64_t a, uint64_t b, unsigned w)
{
        return (~(a & b)) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_nor(uint64_t a, uint64_t b, unsigned w)
{
        return (~(a | b)) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_xnor(uint64_t a, uint64_t b, unsigned w)
{
        return (~(a ^ b)) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_shl(uint64_t a, unsigned n, unsigned w)
{
        return n >= w ? 0 : (a << n) & foamc_bword_mask(w);
}
static inline uint64_t
foamc_bword_shr(uint64_t a, unsigned n, unsigned w)
{
        return n >= w ? 0 : (a & foamc_bword_mask(w)) >> n;
}
static inline uint64_t
foamc_bword_rotl(uint64_t a, unsigned n, unsigned w)
{
        uint64_t m = foamc_bword_mask(w);
        a &= m;
        n %= w;
        return n ? ((a << n) | (a >> (w - n))) & m : a;
}
static inline uint64_t
foamc_bword_rotr(uint64_t a, unsigned n, unsigned w)
{
        uint64_t m = foamc_bword_mask(w);
        a &= m;
        n %= w;
        return n ? ((a >> n) | (a << (w - n))) & m : a;
}
static inline uint64_t
foamc_bword_reverse1(uint64_t x, unsigned w)
{
        return machine_reverse64(x & foamc_bword_mask(w)) >> (64u - w);
}
/* Only defined when width is a multiple of 8. */
static inline uint64_t
foamc_bword_reverse8(uint64_t x, unsigned w)
{
        return machine_bswap64(x & foamc_bword_mask(w)) >> (64u - w);
}
static inline unsigned
foamc_bword_popcount(uint64_t x)
{
        return machine_popcount64(x);
}
static inline unsigned
foamc_bword_ctz(uint64_t x, unsigned w)
{
        unsigned n = machine_ctz64(x);
        return n < w ? n : w;
}
static inline unsigned
foamc_bword_clz(uint64_t x, unsigned w)
{
        return machine_clz64(x & foamc_bword_mask(w)) - (64 - w);
}

/* Constant-width entry points: the compiler sees W as a literal. */
#define FOAMC_BITOPS(W, T)                                                     \
        static inline T foamc_b##W##_not(T a)                                  \
        {                                                                      \
                return (T) foamc_bword_not(a, W);                              \
        }                                                                      \
        static inline T foamc_b##W##_and(T a, T b)                             \
        {                                                                      \
                return (T) foamc_bword_and(a, b, W);                           \
        }                                                                      \
        static inline T foamc_b##W##_or(T a, T b)                              \
        {                                                                      \
                return (T) foamc_bword_or(a, b, W);                            \
        }                                                                      \
        static inline T foamc_b##W##_xor(T a, T b)                             \
        {                                                                      \
                return (T) foamc_bword_xor(a, b, W);                           \
        }                                                                      \
        static inline T foamc_b##W##_andnot(T a, T b)                          \
        {                                                                      \
                return (T) foamc_bword_andnot(a, b, W);                        \
        }                                                                      \
        static inline T foamc_b##W##_ornot(T a, T b)                           \
        {                                                                      \
                return (T) foamc_bword_ornot(a, b, W);                         \
        }                                                                      \
        static inline T foamc_b##W##_nand(T a, T b)                            \
        {                                                                      \
                return (T) foamc_bword_nand(a, b, W);                          \
        }                                                                      \
        static inline T foamc_b##W##_nor(T a, T b)                             \
        {                                                                      \
                return (T) foamc_bword_nor(a, b, W);                           \
        }                                                                      \
        static inline T foamc_b##W##_xnor(T a, T b)                            \
        {                                                                      \
                return (T) foamc_bword_xnor(a, b, W);                          \
        }                                                                      \
        static inline T foamc_b##W##_shl(T a, unsigned n)                      \
        {                                                                      \
                return (T) foamc_bword_shl(a, n, W);                           \
        }                                                                      \
        static inline T foamc_b##W##_shr(T a, unsigned n)                      \
        {                                                                      \
                return (T) foamc_bword_shr(a, n, W);                           \
        }                                                                      \
        static inline T foamc_b##W##_rotl(T a, unsigned n)                     \
        {                                                                      \
                return (T) foamc_bword_rotl(a, n, W);                          \
        }                                                                      \
        static inline T foamc_b##W##_rotr(T a, unsigned n)                     \
        {                                                                      \
                return (T) foamc_bword_rotr(a, n, W);                          \
        }                                                                      \
        static inline T foamc_b##W##_reverse1(T a)                             \
        {                                                                      \
                return (T) foamc_bword_reverse1(a, W);                         \
        }                                                                      \
        static inline unsigned foamc_b##W##_popcount(T a)                      \
        {                                                                      \
                return foamc_bword_popcount((uint64_t) a &                     \
                                            foamc_bword_mask(W));              \
        }                                                                      \
        static inline unsigned foamc_b##W##_clz(T a)                           \
        {                                                                      \
                return foamc_bword_clz(a, W);                                  \
        }                                                                      \
        static inline unsigned foamc_b##W##_ctz(T a)                           \
        {                                                                      \
                return foamc_bword_ctz((uint64_t) a & foamc_bword_mask(W), W); \
        }
FOAMC_BITOPS(1, uint8_t)
FOAMC_BITOPS(2, uint8_t)
FOAMC_BITOPS(4, uint8_t)
FOAMC_BITOPS(8, uint8_t)
FOAMC_BITOPS(16, uint16_t)
FOAMC_BITOPS(32, uint32_t)
FOAMC_BITOPS(64, uint64_t)
#undef FOAMC_BITOPS
#define FOAMC_BYTE_REVERSE(W, T)                                               \
        static inline T foamc_b##W##_reverse8(T a)                             \
        {                                                                      \
                return (T) foamc_bword_reverse8(a, W);                         \
        }
FOAMC_BYTE_REVERSE(8, uint8_t)
FOAMC_BYTE_REVERSE(16, uint16_t)
FOAMC_BYTE_REVERSE(32, uint32_t)
FOAMC_BYTE_REVERSE(64, uint64_t)
#undef FOAMC_BYTE_REVERSE

/* 128-bit carriers are two 64-bit limbs, not compiler-specific __int128. */
static inline foamc_bits128
foamc_b128_not(foamc_bits128 a)
{
        foamc_bits128 r = {~a.lo, ~a.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_and(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 r = {a.lo & b.lo, a.hi & b.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_or(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 r = {a.lo | b.lo, a.hi | b.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_xor(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 r = {a.lo ^ b.lo, a.hi ^ b.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_andnot(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 r = {a.lo & ~b.lo, a.hi & ~b.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_ornot(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 r = {a.lo | ~b.lo, a.hi | ~b.hi};
        return r;
}
static inline foamc_bits128
foamc_b128_nand(foamc_bits128 a, foamc_bits128 b)
{
        return foamc_b128_not(foamc_b128_and(a, b));
}
static inline foamc_bits128
foamc_b128_nor(foamc_bits128 a, foamc_bits128 b)
{
        return foamc_b128_not(foamc_b128_or(a, b));
}
static inline foamc_bits128
foamc_b128_xnor(foamc_bits128 a, foamc_bits128 b)
{
        return foamc_b128_not(foamc_b128_xor(a, b));
}
static inline foamc_bits128
foamc_b128_shl(foamc_bits128 a, unsigned n)
{
        foamc_bits128 r = {0, 0};
        if (n >= 128)
                return r;
        if (n >= 64) {
                r.hi = a.lo << (n - 64);
                return r;
        }
        if (n == 0)
                return a;
        r.lo = a.lo << n;
        r.hi = (a.hi << n) | (a.lo >> (64 - n));
        return r;
}
static inline foamc_bits128
foamc_b128_shr(foamc_bits128 a, unsigned n)
{
        foamc_bits128 r = {0, 0};
        if (n >= 128)
                return r;
        if (n >= 64) {
                r.lo = a.hi >> (n - 64);
                return r;
        }
        if (n == 0)
                return a;
        r.hi = a.hi >> n;
        r.lo = (a.lo >> n) | (a.hi << (64 - n));
        return r;
}
static inline foamc_bits128
foamc_b128_rotl(foamc_bits128 a, unsigned n)
{
        n %= 128;
        if (!n)
                return a;
        return foamc_b128_or(foamc_b128_shl(a, n), foamc_b128_shr(a, 128 - n));
}
static inline foamc_bits128
foamc_b128_rotr(foamc_bits128 a, unsigned n)
{
        n %= 128;
        if (!n)
                return a;
        return foamc_b128_or(foamc_b128_shr(a, n), foamc_b128_shl(a, 128 - n));
}
static inline foamc_bits128
foamc_b128_reverse1(foamc_bits128 a)
{
        foamc_bits128 r = {machine_reverse64(a.hi), machine_reverse64(a.lo)};
        return r;
}
static inline foamc_bits128
foamc_b128_reverse8(foamc_bits128 a)
{
        foamc_bits128 r = {machine_bswap64(a.hi), machine_bswap64(a.lo)};
        return r;
}
static inline unsigned
foamc_b128_popcount(foamc_bits128 a)
{
        return foamc_bword_popcount(a.lo) + foamc_bword_popcount(a.hi);
}
static inline unsigned
foamc_b128_clz(foamc_bits128 a)
{
        return a.hi ? foamc_bword_clz(a.hi, 64)
                    : 64 + foamc_bword_clz(a.lo, 64);
}
static inline unsigned
foamc_b128_ctz(foamc_bits128 a)
{
        return a.lo ? foamc_bword_ctz(a.lo, 64)
                    : 64 + foamc_bword_ctz(a.hi, 64);
}
#endif
