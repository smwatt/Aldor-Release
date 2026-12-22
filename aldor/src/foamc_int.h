/*****************************************************************************
 *
 * foamc_int.h: Width-specific C99 integer primitives shared by generated C
 * and the interpreter.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Width-specific C99 integer primitives shared by generated C and the interpreter.
 * Copyright (C) 2026 Stephen M. Watt. Independent integration draft.
 * Arithmetic execution is for Bits16/32/64 (signed Int / unsigned Nat views).
 * Bits1..8 are storage/logic/conversion carriers, not arithmetic engines.
 * Values are bit patterns: no signed overflow, no implementation-defined signed
 * casts or shifts, and no argument is evaluated more than once.
 */
#ifndef ALDOR_FOAMC_INT_INLINE_H
#define ALDOR_FOAMC_INT_INLINE_H
#include "foamc_core.h"
#include <stdint.h>

/* Products of 16/32-bit magnitudes fit a C99 uint64_t, and signed products fit
 * int64_t. Use that complete intermediate instead of dividing by an operand.
 * The 64-bit case checks the shared exact product, including portable limbs. */
static inline unsigned
foamc_narrow_mul_overflow(uint32_t a, uint32_t b, unsigned width,
                          foamc_signedness sign)
{
        uint64_t signbit = UINT64_C(1) << (width - 1);
        if (sign == FOAMC_UNSIGNED)
                return (uint64_t) a * b > signbit * 2 - 1;
        int64_t sa =
                (int64_t) a - ((a & signbit) ? (int64_t) (signbit * 2) : 0);
        int64_t sb =
                (int64_t) b - ((b & signbit) ? (int64_t) (signbit * 2) : 0);
        int64_t product = sa * sb;
        return product < -(int64_t) signbit || product >= (int64_t) signbit;
}
static inline unsigned
foamc_i16_mul_overflow(uint16_t a, uint16_t b, foamc_signedness sign)
{
        return foamc_narrow_mul_overflow(a, b, 16, sign);
}
static inline unsigned
foamc_i32_mul_overflow(uint32_t a, uint32_t b, foamc_signedness sign)
{
        return foamc_narrow_mul_overflow(a, b, 32, sign);
}
static inline unsigned
foamc_i64_mul_overflow(uint64_t a, uint64_t b, foamc_signedness sign)
{
        uint64_t high, low;
        if (sign == FOAMC_UNSIGNED) {
                machine_mul64(a, b, &high);
                return high != 0;
        }
        int      na = (a >> 63) != 0, nb = (b >> 63) != 0;
        uint64_t ma = na ? UINT64_C(0) - a : a, mb = nb ? UINT64_C(0) - b : b;
        uint64_t limit = (na != nb) ? UINT64_C(0x8000000000000000)
                                    : UINT64_C(0x7fffffffffffffff);
        low = machine_mul64(ma, mb, &high);
        return high != 0 || low > limit;
}

#define FOAMC_DEFINE_COMPUTE(W, T, SIGNBIT, MAXBITS)                           \
        typedef struct {                                                       \
                T        value;                                                \
                unsigned overflow;                                             \
        } foamc_i##W##_result;                                                 \
        typedef struct {                                                       \
                T quotient, remainder;                                         \
        } foamc_i##W##_division;                                               \
        static inline int foamc_i##W##_cmp(T a, T b, foamc_signedness sign)    \
        {                                                                      \
                if (sign == FOAMC_SIGNED) {                                    \
                        a ^= (T) (SIGNBIT);                                    \
                        b ^= (T) (SIGNBIT);                                    \
                }                                                              \
                return (a > b) - (a < b);                                      \
        }                                                                      \
        static inline foamc_i##W##_result foamc_i##W##_add(                    \
                T a, T b, foamc_signedness sign, foamc_arithmetic_mode mode)   \
        {                                                                      \
                foamc_i##W##_result x;                                         \
                x.value = (T) (a + b);                                         \
                x.overflow = sign == FOAMC_SIGNED                              \
                                     ? (unsigned) ((((a ^ x.value) &           \
                                                     (b ^ x.value)) &          \
                                                    (T) (SIGNBIT)) != 0)       \
                                     : (unsigned) (x.value < a);               \
                if (x.overflow && mode == FOAMC_SATURATE)                      \
                        x.value =                                              \
                                (sign == FOAMC_UNSIGNED)                       \
                                        ? (T) (MAXBITS)                        \
                                        : ((a & (T) (SIGNBIT))                 \
                                                   ? (T) (SIGNBIT)             \
                                                   : (T) ((T) (SIGNBIT) - 1)); \
                return x;                                                      \
        }                                                                      \
        static inline foamc_i##W##_result foamc_i##W##_sub(                    \
                T a, T b, foamc_signedness sign, foamc_arithmetic_mode mode)   \
        {                                                                      \
                foamc_i##W##_result x;                                         \
                x.value = (T) (a - b);                                         \
                x.overflow =                                                   \
                        sign == FOAMC_SIGNED                                   \
                                ? (unsigned) ((((a ^ b) & (a ^ x.value)) &     \
                                               (T) (SIGNBIT)) != 0)            \
                                : (unsigned) (a < b);                          \
                if (x.overflow && mode == FOAMC_SATURATE)                      \
                        x.value =                                              \
                                (sign == FOAMC_UNSIGNED)                       \
                                        ? (T) 0                                \
                                        : ((a & (T) (SIGNBIT))                 \
                                                   ? (T) (SIGNBIT)             \
                                                   : (T) ((T) (SIGNBIT) - 1)); \
                return x;                                                      \
        }                                                                      \
        static inline foamc_i##W##_result foamc_i##W##_mul(                    \
                T a, T b, foamc_signedness sign, foamc_arithmetic_mode mode)   \
        {                                                                      \
                foamc_i##W##_result x;                                         \
                x.value = (T) ((uint64_t) a * b);                              \
                x.overflow = foamc_i##W##_mul_overflow(a, b, sign);            \
                if (sign == FOAMC_UNSIGNED) {                                  \
                        if (x.overflow && mode == FOAMC_SATURATE)              \
                                x.value = (T) (MAXBITS);                       \
                }                                                              \
                else {                                                         \
                        int na = (a & (T) (SIGNBIT)) != 0,                     \
                            nb = (b & (T) (SIGNBIT)) != 0;                     \
                        if (x.overflow && mode == FOAMC_SATURATE)              \
                                x.value = (na != nb)                           \
                                                  ? (T) (SIGNBIT)              \
                                                  : (T) ((T) (SIGNBIT) - 1);   \
                }                                                              \
                return x;                                                      \
        }                                                                      \
        static inline foamc_i##W##_result foamc_i##W##_neg(                    \
                T a, foamc_signedness sign, foamc_arithmetic_mode mode)        \
        {                                                                      \
                foamc_i##W##_result x;                                         \
                x.value = (T) (0 - a);                                         \
                x.overflow = (unsigned) (sign == FOAMC_SIGNED &&               \
                                         a == (T) (SIGNBIT));                  \
                if (x.overflow && mode == FOAMC_SATURATE)                      \
                        x.value = (T) ((T) (SIGNBIT) - 1);                     \
                return x;                                                      \
        }                                                                      \
        static inline foamc_i##W##_result foamc_i##W##_abs(                    \
                T a, foamc_signedness sign, foamc_arithmetic_mode mode)        \
        {                                                                      \
                foamc_i##W##_result x = {a, 0};                                \
                return sign == FOAMC_SIGNED && (a & (T) (SIGNBIT))             \
                               ? foamc_i##W##_neg(a, sign, mode)               \
                               : x;                                            \
        }                                                                      \
        static inline foamc_status foamc_i##W##_div(                           \
                T a, T b, foamc_signedness sign, foamc_i##W##_division *out)   \
        {                                                                      \
                T   ma, mb, q, r;                                              \
                int na, nb;                                                    \
                if (!out)                                                      \
                        return FOAMC_BAD_ARGUMENT;                             \
                if (!b)                                                        \
                        return FOAMC_DIVIDE_BY_ZERO;                           \
                if (sign == FOAMC_UNSIGNED) {                                  \
                        out->quotient = a / b;                                 \
                        out->remainder = a % b;                                \
                        return FOAMC_OK;                                       \
                }                                                              \
                na = (a & (T) (SIGNBIT)) != 0;                                 \
                nb = (b & (T) (SIGNBIT)) != 0;                                 \
                if (a == (T) (SIGNBIT) && b == (T) (MAXBITS))                  \
                        return FOAMC_OVERFLOW;                                 \
                ma = na ? (T) (0 - a) : a;                                     \
                mb = nb ? (T) (0 - b) : b;                                     \
                q = ma / mb;                                                   \
                r = ma % mb;                                                   \
                out->quotient = (na != nb) ? (T) (0 - q) : q;                  \
                out->remainder = na ? (T) (0 - r) : r;                         \
                return FOAMC_OK;                                               \
        }                                                                      \
        static inline foamc_status foamc_i##W##_mod(                           \
                T a, T b, foamc_signedness sign, T *out)                       \
        {                                                                      \
                T   ma, mb, r;                                                 \
                int na, nb;                                                    \
                if (!out)                                                      \
                        return FOAMC_BAD_ARGUMENT;                             \
                if (!b)                                                        \
                        return FOAMC_DIVIDE_BY_ZERO;                           \
                if (sign == FOAMC_UNSIGNED) {                                  \
                        *out = a % b;                                          \
                        return FOAMC_OK;                                       \
                }                                                              \
                na = (a & (T) (SIGNBIT)) != 0;                                 \
                nb = (b & (T) (SIGNBIT)) != 0;                                 \
                ma = na ? (T) (0 - a) : a;                                     \
                mb = nb ? (T) (0 - b) : b;                                     \
                r = ma % mb;                                                   \
                *out = (na && r) ? (T) (mb - r) : r;                           \
                return FOAMC_OK;                                               \
        }                                                                      \
        static inline T foamc_i##W##_sar(T a, unsigned n)                      \
        {                                                                      \
                T signfill = (a & (T) (SIGNBIT)) ? (T) (MAXBITS) : 0;          \
                if (n >= W)                                                    \
                        return signfill;                                       \
                if (!n)                                                        \
                        return a;                                              \
                return (T) ((a >> n) | (signfill << (W - n)));                 \
        }                                                                      \
        static inline T foamc_i##W##_shl(T a, unsigned n)                      \
        {                                                                      \
                return n >= W ? (T) 0 : (T) (a << n);                          \
        }                                                                      \
        static inline T foamc_i##W##_shr(T a, unsigned n)                      \
        {                                                                      \
                return n >= W ? (T) 0 : (T) (a >> n);                          \
        }                                                                      \
        static inline T foamc_i##W##_rotl(T a, unsigned n)                     \
        {                                                                      \
                n %= W;                                                        \
                return n ? (T) ((a << n) | (a >> (W - n))) : a;                \
        }                                                                      \
        static inline T foamc_i##W##_rotr(T a, unsigned n)                     \
        {                                                                      \
                n %= W;                                                        \
                return n ? (T) ((a >> n) | (a << (W - n))) : a;                \
        }
FOAMC_DEFINE_COMPUTE(16, uint16_t, UINT16_C(0x8000), UINT16_MAX)
FOAMC_DEFINE_COMPUTE(32, uint32_t, UINT32_C(0x80000000), UINT32_MAX)
FOAMC_DEFINE_COMPUTE(64, uint64_t, UINT64_C(0x8000000000000000), UINT64_MAX)
#undef FOAMC_DEFINE_COMPUTE

/* 32-bit word pairs have a natural C99 64-bit implementation. */
static inline foamc_word_pair
foamc_i32_mulhilo(uint32_t a, uint32_t b)
{
        uint64_t        p = (uint64_t) a * b;
        foamc_word_pair r = {(uint32_t) p, (uint32_t) (p >> 32)};
        return r;
}
static inline foamc_status
foamc_i32_divhilo(uint32_t hi, uint32_t lo, uint32_t d,
                  foamc_word_div_result *out)
{
        uint64_t n, q;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!d)
                return FOAMC_DIVIDE_BY_ZERO;
        n = ((uint64_t) hi << 32) | lo;
        q = n / d;
        out->low = (uint32_t) q;
        out->high = (uint32_t) (q >> 32);
        out->remainder = (uint32_t) (n % d);
        return FOAMC_OK;
}
#endif
