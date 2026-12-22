/*****************************************************************************
 *
 * foamc_float128.h: Portable IEEE 754 binary128 bit representation and
 * classification.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Portable IEEE 754 binary128 bit representation and classification.
 * This carrier is exactly the existing two-limb Bits128 ABI. No host wide
 * integer or floating-point type is required. Arithmetic is implemented in
 * the mandatory software core, not by aliasing this value to host Flo64.
 */
#ifndef ALDOR_FOAMC_FLOAT128_H
#define ALDOR_FOAMC_FLOAT128_H
#include "foamc_types.h"
#ifdef __cplusplus
extern "C" {
#endif

typedef FiBits128 foamc_float128;
typedef enum {
        FOAMC_F128_ZERO = 0,
        FOAMC_F128_SUBNORMAL = 1,
        FOAMC_F128_NORMAL = 2,
        FOAMC_F128_INFINITY = 3,
        FOAMC_F128_QNAN = 4,
        FOAMC_F128_SNAN = 5
} foamc_float128_class;

#define FOAMC_F128_SIGN UINT64_C(0x8000000000000000)
#define FOAMC_F128_EXP_HI UINT64_C(0x7fff000000000000)
#define FOAMC_F128_FRAC_HI UINT64_C(0x0000ffffffffffff)
#define FOAMC_F128_QUIET UINT64_C(0x0000800000000000)

static inline foamc_float128 foamc_f128_bits(uint64_t lo, uint64_t hi);

static inline unsigned
foamc_f128_high_bit(uint64_t x)
{
        unsigned n = 0;
        while (x >> 1) {
                x >>= 1;
                ++n;
        }
        return n;
}
static inline int
foamc_f128_u128_bit(foamc_float128 x, unsigned bit)
{
        return bit < 64 ? (int) ((x.lo >> bit) & 1)
                        : (int) ((x.hi >> (bit - 64)) & 1);
}
static inline int
foamc_f128_u128_any_low(foamc_float128 x, unsigned bits)
{
        if (bits == 0)
                return 0;
        if (bits < 64)
                return (x.lo & ((UINT64_C(1) << bits) - 1)) != 0;
        if (bits == 64)
                return x.lo != 0;
        if (bits < 128)
                return x.lo != 0 ||
                       (x.hi & ((UINT64_C(1) << (bits - 64)) - 1)) != 0;
        return x.lo != 0 || x.hi != 0;
}
static inline uint64_t
foamc_f128_round_shift(foamc_float128 x, unsigned shift)
{
        uint64_t q;
        if (shift == 0)
                q = x.lo;
        else if (shift < 64)
                q = (x.hi << (64 - shift)) | (x.lo >> shift);
        else if (shift < 128)
                q = x.hi >> (shift - 64);
        else
                q = 0;
        if (shift && shift <= 128 && foamc_f128_u128_bit(x, shift - 1)) {
                int sticky = foamc_f128_u128_any_low(x, shift - 1);
                if (sticky || (q & 1))
                        ++q;
        }
        return q;
}
static inline foamc_float128
foamc_f128_shl(foamc_float128 x, unsigned shift)
{
        foamc_float128 r;
        if (shift == 0)
                return x;
        if (shift >= 128)
                return foamc_f128_bits(0, 0);
        if (shift >= 64) {
                r.hi = x.lo << (shift - 64);
                r.lo = 0;
        }
        else {
                r.hi = (x.hi << shift) | (x.lo >> (64 - shift));
                r.lo = x.lo << shift;
        }
        return r;
}

/* Correctly convert the portable binary128 interchange value to IEEE
 * binary16/32/64. Finite values use one RN-even rounding step; NaNs are
 * converted to a quiet NaN and signed zero/infinity retain their sign. */
static inline int
foamc_f128_to_ieee_bits(foamc_float128 x, unsigned width, uint64_t *out)
{
        unsigned precision, exponent_bits, bias;
        if (!out || (width != 16 && width != 32 && width != 64))
                return 0;
        precision = width == 16 ? 11 : width == 32 ? 24 : 53;
        exponent_bits = width == 16 ? 5 : width == 32 ? 8 : 11;
        bias = width == 16 ? 15 : width == 32 ? 127 : 1023;
        unsigned fraction_bits = precision - 1, sign_bit = width - 1;
        uint64_t exp_all = (UINT64_C(1) << exponent_bits) - 1;
        uint64_t sign = (uint64_t) (x.hi >> 63) << sign_bit;
        unsigned source_exp = (unsigned) ((x.hi >> 48) & UINT64_C(0x7fff));
        uint64_t frac_hi = x.hi & FOAMC_F128_FRAC_HI, frac_lo = x.lo;
        if (source_exp == 0x7fff) {
                if (frac_hi || frac_lo)
                        *out = sign | (exp_all << fraction_bits) |
                               (UINT64_C(1) << (fraction_bits - 1));
                else
                        *out = sign | (exp_all << fraction_bits);
                return 1;
        }
        if (source_exp == 0 && frac_hi == 0 && frac_lo == 0) {
                *out = sign;
                return 1;
        }
        foamc_float128 sig = foamc_f128_bits(frac_lo, frac_hi);
        int            exponent;
        if (source_exp) {
                sig.hi |= UINT64_C(1) << 48;
                exponent = (int) source_exp - 16383;
        }
        else {
                unsigned high = sig.hi ? 64 + foamc_f128_high_bit(sig.hi)
                                       : foamc_f128_high_bit(sig.lo);
                exponent = 1 - 16383 - 112 + (int) high;
                sig = foamc_f128_shl(sig, 112 - high);
        }
        int emin = 1 - (int) bias, emax = (int) bias;
        if (exponent > emax) {
                *out = sign | (exp_all << fraction_bits);
                return 1;
        }
        if (exponent >= emin) {
                uint64_t rounded = foamc_f128_round_shift(sig, 113 - precision);
                if (rounded == (UINT64_C(1) << precision)) {
                        rounded >>= 1;
                        ++exponent;
                }
                if (exponent > emax)
                        *out = sign | (exp_all << fraction_bits);
                else
                        *out = sign |
                               ((uint64_t) (exponent + (int) bias)
                                << fraction_bits) |
                               (rounded & ((UINT64_C(1) << fraction_bits) - 1));
        }
        else {
                unsigned shift = (unsigned) (112 - exponent + emin -
                                             (int) precision + 1);
                uint64_t rounded = foamc_f128_round_shift(sig, shift);
                uint64_t hidden = UINT64_C(1) << fraction_bits;
                if (rounded >= hidden)
                        *out = sign | hidden;
                else
                        *out = sign | rounded;
        }
        return 1;
}

/* Exact widening from an IEEE binary16/32/64 interchange bit pattern. */
static inline int
foamc_f128_from_ieee_bits(uint64_t raw, unsigned width, foamc_float128 *out)
{
        unsigned precision, exponent_bits, bias;
        if (!out || (width != 16 && width != 32 && width != 64))
                return 0;
        precision = width == 16 ? 11 : width == 32 ? 24 : 53;
        exponent_bits = width == 16 ? 5 : width == 32 ? 8 : 11;
        bias = width == 16 ? 15 : width == 32 ? 127 : 1023;
        unsigned fraction_bits = precision - 1;
        uint64_t width_mask =
                width == 64 ? UINT64_MAX : ((UINT64_C(1) << width) - 1);
        raw &= width_mask;
        unsigned sign = (unsigned) (raw >> (width - 1));
        uint64_t exp_all = (UINT64_C(1) << exponent_bits) - 1;
        uint64_t exponent = (raw >> fraction_bits) & exp_all;
        uint64_t frac = raw & ((UINT64_C(1) << fraction_bits) - 1);
        uint64_t sign_hi = (uint64_t) sign << 63;
        if (exponent == exp_all) {
                *out = foamc_f128_bits(0,
                                       sign_hi | FOAMC_F128_EXP_HI |
                                               (frac ? FOAMC_F128_QUIET : 0));
                return 1;
        }
        if (exponent == 0 && frac == 0) {
                *out = foamc_f128_bits(0, sign_hi);
                return 1;
        }
        uint64_t sig = frac;
        int      value_exponent;
        if (exponent) {
                sig |= UINT64_C(1) << fraction_bits;
                value_exponent = (int) exponent - (int) bias;
        }
        else {
                unsigned high = foamc_f128_high_bit(sig);
                value_exponent =
                        1 - (int) bias - (int) fraction_bits + (int) high;
                sig <<= (fraction_bits - high);
        }
        unsigned       shift = 113 - precision;
        foamc_float128 wide;
        if (shift >= 64) {
                wide.lo = 0;
                wide.hi = sig << (shift - 64);
        }
        else {
                wide.lo = sig << shift;
                wide.hi = sig >> (64 - shift);
        }
        wide.hi &= ~(UINT64_C(1) << 48);
        wide.hi |= sign_hi | ((uint64_t) (value_exponent + 16383) << 48);
        *out = wide;
        return 1;
}

static inline foamc_float128
foamc_f128_bits(uint64_t lo, uint64_t hi)
{
        foamc_float128 x;
        x.lo = lo;
        x.hi = hi;
        return x;
}
static inline unsigned
foamc_f128_sign(foamc_float128 x)
{
        return (unsigned) (x.hi >> 63);
}
static inline unsigned
foamc_f128_exponent(foamc_float128 x)
{
        return (unsigned) ((x.hi >> 48) & UINT64_C(0x7fff));
}
static inline uint64_t
foamc_f128_fraction_high(foamc_float128 x)
{
        return x.hi & FOAMC_F128_FRAC_HI;
}
static inline uint64_t
foamc_f128_fraction_low(foamc_float128 x)
{
        return x.lo;
}
static inline int
foamc_f128_is_zero(foamc_float128 x)
{
        return foamc_f128_exponent(x) == 0 && x.lo == 0 &&
               foamc_f128_fraction_high(x) == 0;
}
static inline int
foamc_f128_is_inf(foamc_float128 x)
{
        return foamc_f128_exponent(x) == 0x7fff && x.lo == 0 &&
               foamc_f128_fraction_high(x) == 0;
}
static inline int
foamc_f128_is_nan(foamc_float128 x)
{
        return foamc_f128_exponent(x) == 0x7fff &&
               (x.lo != 0 || foamc_f128_fraction_high(x) != 0);
}
static inline int
foamc_f128_is_finite(foamc_float128 x)
{
        return foamc_f128_exponent(x) != 0x7fff;
}
static inline int
foamc_f128_is_negative(foamc_float128 x)
{
        return !foamc_f128_is_nan(x) && !foamc_f128_is_zero(x) &&
               foamc_f128_sign(x);
}
static inline int
foamc_f128_is_positive(foamc_float128 x)
{
        return !foamc_f128_is_nan(x) && !foamc_f128_is_zero(x) &&
               !foamc_f128_sign(x);
}
static inline foamc_float128
foamc_f128_neg(foamc_float128 x)
{
        x.hi ^= FOAMC_F128_SIGN;
        return x;
}
static inline foamc_float128
foamc_f128_abs(foamc_float128 x)
{
        x.hi &= ~FOAMC_F128_SIGN;
        return x;
}
/* Return the adjacent interchange value toward +infinity/-infinity.
 * NaN payloads are preserved, and stepping outward from the corresponding
 * infinity is idempotent. */
static inline foamc_float128
foamc_f128_next(foamc_float128 x)
{
        uint64_t fraction = x.lo | foamc_f128_fraction_high(x);
        unsigned e = foamc_f128_exponent(x);
        if (e == 0x7fff && fraction != 0)
                return x;
        if (e == 0x7fff && !foamc_f128_sign(x))
                return x;
        if (foamc_f128_is_zero(x))
                return foamc_f128_bits(1, 0);
        if (foamc_f128_sign(x)) {
                if (x.lo-- == 0)
                        x.hi--;
        }
        else {
                if (++x.lo == 0)
                        x.hi++;
        }
        return x;
}
static inline foamc_float128
foamc_f128_prev(foamc_float128 x)
{
        uint64_t fraction = x.lo | foamc_f128_fraction_high(x);
        unsigned e = foamc_f128_exponent(x);
        if (e == 0x7fff && fraction != 0)
                return x;
        if (e == 0x7fff && foamc_f128_sign(x))
                return x;
        if (foamc_f128_is_zero(x)) {
                x = foamc_f128_bits(1, FOAMC_F128_SIGN);
                return x;
        }
        if (foamc_f128_sign(x)) {
                if (++x.lo == 0)
                        x.hi++;
        }
        else {
                if (x.lo-- == 0)
                        x.hi--;
        }
        return x;
}
static inline int
foamc_f128_is_normal(foamc_float128 x)
{
        return foamc_f128_exponent(x) != 0 && foamc_f128_exponent(x) != 0x7fff;
}
static inline int
foamc_f128_is_subnormal(foamc_float128 x)
{
        return foamc_f128_exponent(x) == 0 &&
               (x.lo != 0 || foamc_f128_fraction_high(x) != 0);
}
static inline foamc_float128_class
foamc_f128_classify(foamc_float128 x)
{
        unsigned e = foamc_f128_exponent(x);
        if (e == 0)
                return (x.lo || foamc_f128_fraction_high(x))
                               ? FOAMC_F128_SUBNORMAL
                               : FOAMC_F128_ZERO;
        if (e != 0x7fff)
                return FOAMC_F128_NORMAL;
        if (!(x.lo || foamc_f128_fraction_high(x)))
                return FOAMC_F128_INFINITY;
        return (foamc_f128_fraction_high(x) & FOAMC_F128_QUIET)
                       ? FOAMC_F128_QNAN
                       : FOAMC_F128_SNAN;
}
/* IEEE comparisons are implemented on the interchange encoding. They do not
 * depend on host floating-point types or the host's NaN comparison behavior. */
static inline int
foamc_f128_cmp(foamc_float128 a, foamc_float128 b)
{
        unsigned sa = foamc_f128_sign(a), sb = foamc_f128_sign(b);
        if (foamc_f128_is_nan(a) || foamc_f128_is_nan(b))
                return 0;
        if (foamc_f128_is_zero(a) && foamc_f128_is_zero(b))
                return 0;
        if (a.hi == b.hi && a.lo == b.lo)
                return 0;
        if (sa != sb)
                return sa ? -1 : 1;
        if (a.hi != b.hi) {
                int less = a.hi < b.hi;
                return (less != (int) sa) ? -1 : 1;
        }
        return ((a.lo < b.lo) != (int) sa) ? -1 : 1;
}
static inline int
foamc_f128_class_code(foamc_float128 x)
{
        foamc_float128_class c = foamc_f128_classify(x);
        if (c == FOAMC_F128_ZERO)
                return FOAMC_FLOAT_CLASS_ZERO;
        if (c == FOAMC_F128_SUBNORMAL)
                return FOAMC_FLOAT_CLASS_SUBNORMAL;
        if (c == FOAMC_F128_NORMAL)
                return FOAMC_FLOAT_CLASS_NORMAL;
        if (c == FOAMC_F128_INFINITY)
                return FOAMC_FLOAT_CLASS_INFINITY;
        return FOAMC_FLOAT_CLASS_NAN;
}
static inline foamc_float128
foamc_f128_minmax(foamc_float128 a, foamc_float128 b, int maximum)
{
        int ca = foamc_f128_class_code(a), cb = foamc_f128_class_code(b), c;
        if (ca == FOAMC_FLOAT_CLASS_NAN)
                return cb == FOAMC_FLOAT_CLASS_NAN
                               ? foamc_f128_bits(0,
                                                 UINT64_C(0x7fff800000000000))
                               : b;
        if (cb == FOAMC_FLOAT_CLASS_NAN)
                return a;
        if (ca == FOAMC_FLOAT_CLASS_ZERO && cb == FOAMC_FLOAT_CLASS_ZERO) {
                if (maximum)
                        return foamc_f128_bits(0,
                                               (a.hi & b.hi) & FOAMC_F128_SIGN);
                return foamc_f128_bits(0, (a.hi | b.hi) & FOAMC_F128_SIGN);
        }
        c = foamc_f128_cmp(a, b);
        return (maximum ? (c >= 0) : (c <= 0)) ? a : b;
}
static inline int
foamc_f128_eq(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_is_nan(a) && !foamc_f128_is_nan(b) &&
               ((foamc_f128_is_zero(a) && foamc_f128_is_zero(b)) ||
                (a.hi == b.hi && a.lo == b.lo));
}
static inline int
foamc_f128_ne(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_eq(a, b);
}
static inline int
foamc_f128_lt(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_is_nan(a) && !foamc_f128_is_nan(b) &&
               foamc_f128_cmp(a, b) < 0;
}
static inline int
foamc_f128_le(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_is_nan(a) && !foamc_f128_is_nan(b) &&
               foamc_f128_cmp(a, b) <= 0;
}
static inline int
foamc_f128_gt(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_is_nan(a) && !foamc_f128_is_nan(b) &&
               foamc_f128_cmp(a, b) > 0;
}
static inline int
foamc_f128_ge(foamc_float128 a, foamc_float128 b)
{
        return !foamc_f128_is_nan(a) && !foamc_f128_is_nan(b) &&
               foamc_f128_cmp(a, b) >= 0;
}
static inline foamc_float128
foamc_f128_zero(void)
{
        return foamc_f128_bits(0, 0);
}
static inline foamc_float128
foamc_f128_one(void)
{
        return foamc_f128_bits(0, UINT64_C(0x3fff000000000000));
}
static inline foamc_float128
foamc_f128_neg_zero(void)
{
        return foamc_f128_bits(0, FOAMC_F128_SIGN);
}
static inline foamc_float128
foamc_f128_neg_one(void)
{
        return foamc_f128_bits(0, UINT64_C(0xbfff000000000000));
}
static inline foamc_float128
foamc_f128_min_val(void)
{
        return foamc_f128_bits(UINT64_MAX, UINT64_C(0xfffeffffffffffff));
}
static inline foamc_float128
foamc_f128_max_val(void)
{
        return foamc_f128_bits(UINT64_MAX, UINT64_C(0x7ffeffffffffffff));
}
static inline foamc_float128
foamc_f128_eps(void)
{
        return foamc_f128_bits(0, UINT64_C(0x3f8f000000000000));
}
static inline foamc_float128
foamc_f128_min_norm(void)
{
        return foamc_f128_bits(0, UINT64_C(0x0001000000000000));
}
static inline foamc_float128
foamc_f128_min_sub(void)
{
        return foamc_f128_bits(1, 0);
}
static inline foamc_float128
foamc_f128_pos_inf(void)
{
        return foamc_f128_bits(0, UINT64_C(0x7fff000000000000));
}
static inline foamc_float128
foamc_f128_neg_inf(void)
{
        return foamc_f128_bits(0, UINT64_C(0xffff000000000000));
}
static inline foamc_float128
foamc_f128_qnan(void)
{
        return foamc_f128_bits(0, UINT64_C(0x7fff800000000000));
}

#ifdef __cplusplus
}
#endif
#endif
