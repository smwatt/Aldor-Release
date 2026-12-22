/*****************************************************************************
 *
 * foamc_float128_arith.h: Fixed-width portable IEEE binary128 arithmetic
 * helpers.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Fixed-width portable IEEE binary128 arithmetic helpers. */
#ifndef ALDOR_FOAMC_FLOAT128_ARITH_H
#define ALDOR_FOAMC_FLOAT128_ARITH_H
#include "foamc_float128.h"
#include "foamc_core.h"

typedef struct {
        uint64_t lo, hi;
} foamc_f128_u128;

static inline int
foamc_f128_u128_zero(foamc_f128_u128 a)
{
        return a.lo == 0 && a.hi == 0;
}
static inline int
foamc_f128_u128_cmp(foamc_f128_u128 a, foamc_f128_u128 b)
{
        if (a.hi != b.hi)
                return a.hi < b.hi ? -1 : 1;
        if (a.lo != b.lo)
                return a.lo < b.lo ? -1 : 1;
        return 0;
}
static inline foamc_f128_u128
foamc_f128_u128_add(foamc_f128_u128 a, foamc_f128_u128 b)
{
        foamc_f128_u128 r;
        r.lo = a.lo + b.lo;
        r.hi = a.hi + b.hi + (r.lo < a.lo);
        return r;
}
static inline foamc_f128_u128
foamc_f128_u128_sub(foamc_f128_u128 a, foamc_f128_u128 b)
{
        foamc_f128_u128 r;
        r.lo = a.lo - b.lo;
        r.hi = a.hi - b.hi - (a.lo < b.lo);
        return r;
}
static inline foamc_f128_u128
foamc_f128_u128_shl(foamc_f128_u128 a, unsigned n)
{
        foamc_f128_u128 r;
        if (n == 0)
                return a;
        if (n < 64) {
                r.hi = (a.hi << n) | (a.lo >> (64 - n));
                r.lo = a.lo << n;
                return r;
        }
        if (n < 128) {
                r.hi = a.lo << (n - 64);
                r.lo = 0;
                return r;
        }
        r.hi = 0;
        r.lo = 0;
        return r;
}
static inline foamc_f128_u128
foamc_f128_u128_shr(foamc_f128_u128 a, unsigned n)
{
        foamc_f128_u128 r;
        if (n == 0)
                return a;
        if (n < 64) {
                r.lo = (a.lo >> n) | (a.hi << (64 - n));
                r.hi = a.hi >> n;
                return r;
        }
        if (n < 128) {
                r.lo = a.hi >> (n - 64);
                r.hi = 0;
                return r;
        }
        r.hi = 0;
        r.lo = 0;
        return r;
}
static inline foamc_f128_u128
foamc_f128_u128_shr_jam(foamc_f128_u128 a, unsigned n)
{
        foamc_f128_u128 r = foamc_f128_u128_shr(a, n);
        if (n >= 128) {
                if (!foamc_f128_u128_zero(a))
                        r.lo |= 1;
                return r;
        }
        if (n) {
                foamc_f128_u128 restored = foamc_f128_u128_shl(r, n);
                if (restored.lo != a.lo || restored.hi != a.hi)
                        r.lo |= 1;
        }
        return r;
}
static inline unsigned
foamc_f128_u128_msb(foamc_f128_u128 a)
{
        uint64_t x;
        unsigned bit = 0;
        if (a.hi) {
                x = a.hi;
                bit = 64;
        }
        else
                x = a.lo;
        while (x >> 1) {
                x >>= 1;
                ++bit;
        }
        return bit;
}
static inline foamc_f128_u128
foamc_f128_u128_inc(foamc_f128_u128 a)
{
        if (++a.lo == 0)
                ++a.hi;
        return a;
}

#define FOAMC_F128_BIAS 16383
#define FOAMC_F128_EMIN (-16382)
#define FOAMC_F128_EMAX 16383
#define FOAMC_F128_SIG_TOP 115

static inline foamc_f128_u128
foamc_f128_unpack_sig(foamc_float128 x, int *exponent)
{
        unsigned        encoded = foamc_f128_exponent(x);
        foamc_f128_u128 sig;
        sig.lo = x.lo;
        sig.hi = foamc_f128_fraction_high(x);
        if (encoded) {
                sig.hi |= UINT64_C(0x0001000000000000);
                *exponent = (int) encoded - FOAMC_F128_BIAS;
        }
        else {
                unsigned top;
                *exponent = FOAMC_F128_EMIN;
                if (foamc_f128_u128_zero(sig))
                        return sig;
                top = foamc_f128_u128_msb(sig);
                if (top < 112) {
                        unsigned shift = 112 - top;
                        sig = foamc_f128_u128_shl(sig, shift);
                        *exponent -= (int) shift;
                }
        }
        return foamc_f128_u128_shl(sig, 3);
}

static inline foamc_float128
foamc_f128_round_pack(unsigned sign, int exponent, foamc_f128_u128 sig)
{
        foamc_f128_u128 q;
        unsigned        top, round_bits;
        uint64_t        encoded;
        if (foamc_f128_u128_zero(sig))
                return foamc_f128_bits(0, (uint64_t) sign << 63);
        top = foamc_f128_u128_msb(sig);
        if (top > FOAMC_F128_SIG_TOP) {
                unsigned shift = top - FOAMC_F128_SIG_TOP;
                sig = foamc_f128_u128_shr_jam(sig, shift);
                exponent += (int) shift;
        }
        else if (top < FOAMC_F128_SIG_TOP) {
                unsigned shift = FOAMC_F128_SIG_TOP - top;
                sig = foamc_f128_u128_shl(sig, shift);
                exponent -= (int) shift;
        }
        if (exponent < FOAMC_F128_EMIN) {
                sig = foamc_f128_u128_shr_jam(
                        sig, (unsigned) (FOAMC_F128_EMIN - exponent));
                exponent = FOAMC_F128_EMIN;
        }
        round_bits = (unsigned) (sig.lo & 7);
        q = foamc_f128_u128_shr(sig, 3);
        if (round_bits > 4 || (round_bits == 4 && (q.lo & 1)))
                q = foamc_f128_u128_inc(q);
        if (q.hi & (UINT64_C(1) << 49)) {
                q = foamc_f128_u128_shr(q, 1);
                ++exponent;
        }
        if (exponent > FOAMC_F128_EMAX)
                return foamc_f128_bits(0, ((uint64_t) sign << 63) |
                                                  FOAMC_F128_EXP_HI);
        if (foamc_f128_u128_zero(q))
                return foamc_f128_bits(0, (uint64_t) sign << 63);
        if (exponent == FOAMC_F128_EMIN && !(q.hi & (UINT64_C(1) << 48)))
                encoded = 0;
        else
                encoded = (uint64_t) (exponent + FOAMC_F128_BIAS);
        return foamc_f128_bits(q.lo, ((uint64_t) sign << 63) | (encoded << 48) |
                                             (q.hi & FOAMC_F128_FRAC_HI));
}

static inline foamc_float128
foamc_f128_add(foamc_float128 a, foamc_float128 b)
{
        unsigned        sa = foamc_f128_sign(a), sb = foamc_f128_sign(b);
        int             ea = 0, eb = 0, cmp;
        foamc_f128_u128 xa, xb, sum;
        if (foamc_f128_is_nan(a) || foamc_f128_is_nan(b))
                return foamc_f128_qnan();
        if (foamc_f128_is_inf(a) || foamc_f128_is_inf(b)) {
                if (foamc_f128_is_inf(a) && foamc_f128_is_inf(b) && sa != sb)
                        return foamc_f128_qnan();
                return foamc_f128_is_inf(a) ? a : b;
        }
        if (foamc_f128_is_zero(a) && foamc_f128_is_zero(b))
                return foamc_f128_bits(0, (uint64_t) (sa == sb ? sa : 0) << 63);
        if (foamc_f128_is_zero(a))
                return b;
        if (foamc_f128_is_zero(b))
                return a;
        xa = foamc_f128_unpack_sig(a, &ea);
        xb = foamc_f128_unpack_sig(b, &eb);
        cmp = ea == eb ? foamc_f128_u128_cmp(xa, xb) : (ea < eb ? -1 : 1);
        if (sa != sb && cmp == 0)
                return foamc_f128_zero();
        if (cmp < 0) {
                foamc_float128 t = a;
                a = b;
                b = t;
                {
                        foamc_f128_u128 u = xa;
                        xa = xb;
                        xb = u;
                }
                {
                        int e = ea;
                        ea = eb;
                        eb = e;
                }
                {
                        unsigned s = sa;
                        sa = sb;
                        sb = s;
                }
        }
        xb = foamc_f128_u128_shr_jam(xb, (unsigned) (ea - eb));
        if (sa == sb) {
                sum = foamc_f128_u128_add(xa, xb);
                return foamc_f128_round_pack(sa, ea, sum);
        }
        sum = foamc_f128_u128_sub(xa, xb);
        if (foamc_f128_u128_zero(sum))
                return foamc_f128_zero();
        return foamc_f128_round_pack(sa, ea, sum);
}

static inline foamc_float128
foamc_f128_sub(foamc_float128 a, foamc_float128 b)
{
        return foamc_f128_add(a, foamc_f128_neg(b));
}

static inline foamc_float128
foamc_f128_div(foamc_float128 a, foamc_float128 b)
{
        unsigned        sign = foamc_f128_sign(a) ^ foamc_f128_sign(b);
        int             ea = 0, eb = 0, exponent;
        unsigned        i;
        foamc_f128_u128 numerator, denominator, remainder, quotient;
        if (foamc_f128_is_nan(a) || foamc_f128_is_nan(b))
                return foamc_f128_qnan();
        if ((foamc_f128_is_zero(a) && foamc_f128_is_zero(b)) ||
            (foamc_f128_is_inf(a) && foamc_f128_is_inf(b)))
                return foamc_f128_qnan();
        if (foamc_f128_is_inf(a) || foamc_f128_is_zero(b))
                return foamc_f128_bits(0, ((uint64_t) sign << 63) |
                                                  FOAMC_F128_EXP_HI);
        if (foamc_f128_is_inf(b) || foamc_f128_is_zero(a))
                return foamc_f128_bits(0, (uint64_t) sign << 63);
        numerator = foamc_f128_u128_shr(foamc_f128_unpack_sig(a, &ea), 3);
        denominator = foamc_f128_u128_shr(foamc_f128_unpack_sig(b, &eb), 3);
        exponent = ea - eb;
        if (foamc_f128_u128_cmp(numerator, denominator) < 0) {
                numerator = foamc_f128_u128_shl(numerator, 1);
                --exponent;
        }
        remainder = foamc_f128_u128_sub(numerator, denominator);
        quotient.lo = 1;
        quotient.hi = 0;
        for (i = 0; i < FOAMC_F128_SIG_TOP; ++i) {
                remainder = foamc_f128_u128_shl(remainder, 1);
                quotient = foamc_f128_u128_shl(quotient, 1);
                if (foamc_f128_u128_cmp(remainder, denominator) >= 0) {
                        remainder = foamc_f128_u128_sub(remainder, denominator);
                        quotient.lo |= 1;
                }
        }
        if (!foamc_f128_u128_zero(remainder))
                quotient.lo |= 1;
        return foamc_f128_round_pack(sign, exponent, quotient);
}

typedef struct {
        uint64_t limb[4];
} foamc_f128_u256;
static inline foamc_f128_u256
foamc_f128_u128_mul(foamc_f128_u128 a, foamc_f128_u128 b)
{
        foamc_f128_u256 r = {{0, 0, 0, 0}};
        foamc_word_pair p00 = foamc_word_mul(a.lo, b.lo),
                        p01 = foamc_word_mul(a.lo, b.hi);
        foamc_word_pair p10 = foamc_word_mul(a.hi, b.lo),
                        p11 = foamc_word_mul(a.hi, b.hi);
        uint64_t        old, carry0, carry1, carry2;
        r.limb[0] = p00.low;
        r.limb[1] = p00.high;
        old = r.limb[1];
        r.limb[1] += p01.low;
        carry0 = r.limb[1] < old;
        old = r.limb[1];
        r.limb[1] += p10.low;
        carry1 = r.limb[1] < old;
        r.limb[2] = p01.high + p10.high;
        carry2 = r.limb[2] < p01.high;
        old = r.limb[2];
        r.limb[2] += p11.low;
        carry2 += (r.limb[2] < old);
        old = r.limb[2];
        r.limb[2] += carry0 + carry1;
        carry2 += (r.limb[2] < old);
        r.limb[3] = p11.high + carry2;
        (void) carry2;
        return r;
}
static inline unsigned
foamc_f128_msb_words(uint64_t hi, uint64_t lo)
{
        foamc_f128_u128 x;
        x.lo = lo;
        x.hi = hi;
        return foamc_f128_u128_msb(x);
}
static inline foamc_f128_u128
foamc_f128_u256_shr_jam_to_u128(foamc_f128_u256 a, unsigned n)
{
        unsigned        word = n / 64, shift = n % 64;
        foamc_f128_u128 r;
        uint64_t        sticky = 0;
        unsigned        i;
        for (i = 0; i < word; ++i)
                sticky |= a.limb[i];
        if (shift)
                sticky |= a.limb[word] & ((UINT64_C(1) << shift) - 1);
        r.lo = (a.limb[word] >> shift) |
               (shift ? (a.limb[word + 1] << (64 - shift)) : 0);
        r.hi = (a.limb[word + 1] >> shift) |
               (shift ? (a.limb[word + 2] << (64 - shift)) : 0);
        if (sticky)
                r.lo |= 1;
        return r;
}
static inline foamc_float128
foamc_f128_mul(foamc_float128 a, foamc_float128 b)
{
        unsigned        sign = foamc_f128_sign(a) ^ foamc_f128_sign(b);
        int             ea = 0, eb = 0;
        foamc_f128_u128 xa, xb;
        foamc_f128_u128 rounded;
        foamc_f128_u256 product;
        unsigned        top, shift;
        if (foamc_f128_is_nan(a) || foamc_f128_is_nan(b))
                return foamc_f128_qnan();
        if ((foamc_f128_is_zero(a) && foamc_f128_is_inf(b)) ||
            (foamc_f128_is_inf(a) && foamc_f128_is_zero(b)))
                return foamc_f128_qnan();
        if (foamc_f128_is_inf(a) || foamc_f128_is_inf(b))
                return foamc_f128_bits(0, ((uint64_t) sign << 63) |
                                                  FOAMC_F128_EXP_HI);
        if (foamc_f128_is_zero(a) || foamc_f128_is_zero(b))
                return foamc_f128_bits(0, (uint64_t) sign << 63);
        xa = foamc_f128_unpack_sig(a, &ea);
        xb = foamc_f128_unpack_sig(b, &eb);
        xa = foamc_f128_u128_shr(xa, 3);
        xb = foamc_f128_u128_shr(xb, 3);
        product = foamc_f128_u128_mul(xa, xb);
        top = product.limb[3]
                      ? 192 + foamc_f128_msb_words(0, product.limb[3])
                      : (product.limb[2]
                                 ? 128 + foamc_f128_msb_words(0,
                                                              product.limb[2])
                                 : (product.limb[1]
                                            ? 64 + foamc_f128_msb_words(
                                                           0, product.limb[1])
                                            : foamc_f128_msb_words(
                                                      0, product.limb[0])));
        shift = top - FOAMC_F128_SIG_TOP;
        rounded = foamc_f128_u256_shr_jam_to_u128(product, shift);
        return foamc_f128_round_pack(sign, ea + eb + (top > 224), rounded);
}

static inline int
foamc_f128_u256_cmp(foamc_f128_u256 a, foamc_f128_u256 b)
{
        int i;
        for (i = 3; i >= 0; --i)
                if (a.limb[i] != b.limb[i])
                        return a.limb[i] < b.limb[i] ? -1 : 1;
        return 0;
}
static inline foamc_f128_u256
foamc_f128_u256_shl2(foamc_f128_u256 a, unsigned low)
{
        foamc_f128_u256 r;
        unsigned        i;
        for (i = 3; i > 0; --i)
                r.limb[i] = (a.limb[i] << 2) | (a.limb[i - 1] >> 62);
        r.limb[0] = (a.limb[0] << 2) | (low & 3u);
        return r;
}
static inline foamc_f128_u256
foamc_f128_u256_sub(foamc_f128_u256 a, foamc_f128_u256 b)
{
        unsigned i;
        uint64_t borrow = 0;
        for (i = 0; i < 4; ++i) {
                uint64_t x = a.limb[i], y = b.limb[i];
                a.limb[i] = x - y - borrow;
                borrow = (x < y) || (borrow && x == y);
        }
        return a;
}
static inline unsigned
foamc_f128_u256_pair(foamc_f128_u256 a, unsigned pair)
{
        unsigned bit = pair * 2, word = bit / 64, shift = bit % 64;
        return (unsigned) ((a.limb[word] >> shift) & 3u);
}
static inline foamc_f128_u256
foamc_f128_u256_from_u128_shl(foamc_f128_u128 a, unsigned shift)
{
        foamc_f128_u256 r = {{0, 0, 0, 0}};
        unsigned        word = shift / 64, bits = shift % 64;
        r.limb[word] |= a.lo << bits;
        if (bits) {
                r.limb[word + 1] |= a.lo >> (64 - bits);
                r.limb[word + 1] |= a.hi << bits;
                r.limb[word + 2] |= a.hi >> (64 - bits);
        }
        else
                r.limb[word + 1] |= a.hi;
        return r;
}
static inline foamc_float128
foamc_f128_sqrt(foamc_float128 a)
{
        unsigned        i;
        int             exponent = 0;
        foamc_f128_u128 significand, root = {0, 0};
        foamc_f128_u256 radicand = {{0, 0, 0, 0}}, remainder = {{0, 0, 0, 0}},
                        trial = {{0, 0, 0, 0}};
        if (foamc_f128_is_nan(a))
                return foamc_f128_qnan();
        if (foamc_f128_is_zero(a))
                return a;
        if (foamc_f128_sign(a))
                return foamc_f128_qnan();
        if (foamc_f128_is_inf(a))
                return a;
        significand =
                foamc_f128_u128_shr(foamc_f128_unpack_sig(a, &exponent), 3);
        if (exponent % 2) {
                significand = foamc_f128_u128_shl(significand, 1);
                --exponent;
        }
        radicand = foamc_f128_u256_from_u128_shl(significand, 118);
        for (i = 116; i > 0; --i) {
                unsigned pair = foamc_f128_u256_pair(radicand, i - 1);
                remainder = foamc_f128_u256_shl2(remainder, pair);
                trial.limb[0] = root.lo;
                trial.limb[1] = root.hi;
                trial.limb[2] = trial.limb[3] = 0;
                trial = foamc_f128_u256_shl2(trial, 1);
                if (foamc_f128_u256_cmp(remainder, trial) >= 0) {
                        remainder = foamc_f128_u256_sub(remainder, trial);
                        root = foamc_f128_u128_shl(root, 1);
                        root.lo |= 1;
                }
                else
                        root = foamc_f128_u128_shl(root, 1);
        }
        if (remainder.limb[0] || remainder.limb[1] || remainder.limb[2] ||
            remainder.limb[3])
                root.lo |= 1;
        return foamc_f128_round_pack(0, exponent / 2, root);
}

#undef FOAMC_F128_BIAS
#undef FOAMC_F128_EMIN
#undef FOAMC_F128_EMAX
#undef FOAMC_F128_SIG_TOP
#endif
