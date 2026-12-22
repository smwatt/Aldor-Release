/*****************************************************************************
 *
 * foamc_float16.h: Portable IEEE binary16 arithmetic over the explicit
 * 16-bit interchange.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Portable IEEE binary16 arithmetic over the explicit 16-bit interchange
 * carrier. No host _Float16 or binary32 aliasing is used. */
#ifndef ALDOR_FOAMC_FLOAT16_H
#define ALDOR_FOAMC_FLOAT16_H
#include <stdint.h>
#include "foamc_types.h"

static inline unsigned
foamc_f16_exp(uint16_t a)
{
        return (a >> 10) & 31u;
}
static inline unsigned
foamc_f16_frac(uint16_t a)
{
        return a & 1023u;
}
static inline unsigned
foamc_f16_sign(uint16_t a)
{
        return a >> 15;
}
static inline int
foamc_f16_nan(uint16_t a)
{
        return foamc_f16_exp(a) == 31u && foamc_f16_frac(a) != 0;
}
static inline int
foamc_f16_inf(uint16_t a)
{
        return foamc_f16_exp(a) == 31u && foamc_f16_frac(a) == 0;
}
static inline int
foamc_f16_zero(uint16_t a)
{
        return (a & 0x7fffu) == 0;
}
static inline uint16_t
foamc_f16_qnan(void)
{
        return UINT16_C(0x7e00);
}
static inline uint32_t
foamc_f16_shr_jam(uint32_t x, unsigned n)
{
        if (!n)
                return x;
        if (n >= 32)
                return x ? 1u : 0u;
        return (x >> n) | ((x & ((UINT32_C(1) << n) - 1u)) ? 1u : 0u);
}
static inline uint32_t
foamc_f16_unpack(uint16_t a, int *e)
{
        unsigned ex = foamc_f16_exp(a);
        uint32_t sig = foamc_f16_frac(a);
        if (ex) {
                sig |= 1024u;
                *e = (int) ex - 15;
        }
        else {
                *e = -14;
                if (!sig)
                        return 0;
                while (sig < 1024u) {
                        sig <<= 1;
                        --*e;
                }
        }
        return sig << 3;
}
static inline uint16_t
foamc_f16_round_pack(unsigned sign, int e, uint32_t sig)
{
        unsigned top = 0, rb;
        uint32_t q, x = sig;
        uint16_t signbit = (uint16_t) (sign << 15);
        if (!sig)
                return signbit;
        while (x >> 1) {
                x >>= 1;
                ++top;
        }
        if (top > 13) {
                unsigned n = top - 13;
                sig = foamc_f16_shr_jam(sig, n);
                e += (int) n;
        }
        else if (top < 13) {
                unsigned n = 13 - top;
                sig <<= n;
                e -= (int) n;
        }
        if (e < -14) {
                sig = foamc_f16_shr_jam(sig, (unsigned) (-14 - e));
                e = -14;
        }
        rb = sig & 7u;
        q = sig >> 3;
        if (rb > 4u || (rb == 4u && (q & 1u)))
                ++q;
        if (q >= 2048u) {
                q >>= 1;
                ++e;
        }
        if (e > 15)
                return (uint16_t) (signbit | UINT16_C(0x7c00));
        if (q < 1024u)
                return (uint16_t) (signbit | (uint16_t) q);
        return (uint16_t) (signbit | (uint16_t) ((unsigned) (e + 15) << 10) |
                           (uint16_t) (q - 1024u));
}
static inline uint16_t
foamc_f16_neg(uint16_t a)
{
        return (uint16_t) (a ^ UINT16_C(0x8000));
}
static inline uint16_t
foamc_f16_abs(uint16_t a)
{
        return (uint16_t) (a & UINT16_C(0x7fff));
}
static inline uint16_t
foamc_f16_add(uint16_t a, uint16_t b)
{
        unsigned sa = foamc_f16_sign(a), sb = foamc_f16_sign(b);
        int      ea = 0, eb = 0, cmp;
        uint32_t xa, xb, z;
        if (foamc_f16_nan(a) || foamc_f16_nan(b))
                return foamc_f16_qnan();
        if (foamc_f16_inf(a) || foamc_f16_inf(b)) {
                if (foamc_f16_inf(a) && foamc_f16_inf(b) && sa != sb)
                        return foamc_f16_qnan();
                return foamc_f16_inf(a) ? a : b;
        }
        if (foamc_f16_zero(a) && foamc_f16_zero(b))
                return (sa && sb) ? UINT16_C(0x8000) : 0;
        if (foamc_f16_zero(a))
                return b;
        if (foamc_f16_zero(b))
                return a;
        xa = foamc_f16_unpack(a, &ea);
        xb = foamc_f16_unpack(b, &eb);
        cmp = ea == eb ? (xa > xb ? 1 : xa < xb ? -1 : 0) : (ea > eb ? 1 : -1);
        if (cmp < 0) {
                uint32_t tx = xa;
                xa = xb;
                xb = tx;
                {
                        int te = ea;
                        ea = eb;
                        eb = te;
                }
                {
                        unsigned ts = sa;
                        sa = sb;
                        sb = ts;
                }
        }
        xb = foamc_f16_shr_jam(xb, (unsigned) (ea - eb));
        if (sa == sb) {
                z = xa + xb;
                return foamc_f16_round_pack(sa, ea, z);
        }
        if (xa == xb)
                return 0;
        z = xa - xb;
        return foamc_f16_round_pack(sa, ea, z);
}
static inline uint16_t
foamc_f16_sub(uint16_t a, uint16_t b)
{
        return foamc_f16_add(a, foamc_f16_neg(b));
}
static inline uint16_t
foamc_f16_mul(uint16_t a, uint16_t b)
{
        unsigned sign = foamc_f16_sign(a) ^ foamc_f16_sign(b);
        int      ea = 0, eb = 0;
        uint32_t xa, xb, p;
        if (foamc_f16_nan(a) || foamc_f16_nan(b))
                return foamc_f16_qnan();
        if ((foamc_f16_zero(a) && foamc_f16_inf(b)) ||
            (foamc_f16_inf(a) && foamc_f16_zero(b)))
                return foamc_f16_qnan();
        if (foamc_f16_inf(a) || foamc_f16_inf(b))
                return (uint16_t) ((sign << 15) | 0x7c00u);
        if (foamc_f16_zero(a) || foamc_f16_zero(b))
                return (uint16_t) (sign << 15);
        xa = foamc_f16_unpack(a, &ea) >> 3;
        xb = foamc_f16_unpack(b, &eb) >> 3;
        p = xa * xb;
        return foamc_f16_round_pack(sign, ea + eb - 10, p << 3);
}
static inline uint16_t
foamc_f16_div(uint16_t a, uint16_t b)
{
        unsigned sign = foamc_f16_sign(a) ^ foamc_f16_sign(b);
        int      ea = 0, eb = 0, e;
        uint32_t xa, xb, n, q, r;
        if (foamc_f16_nan(a) || foamc_f16_nan(b))
                return foamc_f16_qnan();
        if ((foamc_f16_zero(a) && foamc_f16_zero(b)) ||
            (foamc_f16_inf(a) && foamc_f16_inf(b)))
                return foamc_f16_qnan();
        if (foamc_f16_inf(a) || foamc_f16_zero(b))
                return (uint16_t) ((sign << 15) | 0x7c00u);
        if (foamc_f16_inf(b) || foamc_f16_zero(a))
                return (uint16_t) (sign << 15);
        xa = foamc_f16_unpack(a, &ea) >> 3;
        xb = foamc_f16_unpack(b, &eb) >> 3;
        e = ea - eb;
        if (xa < xb) {
                xa <<= 1;
                --e;
        }
        n = xa << 13;
        q = n / xb;
        r = n % xb;
        if (r)
                q |= 1u;
        return foamc_f16_round_pack(sign, e, q);
}
static inline uint32_t
foamc_f16_isqrt(uint32_t n)
{
        uint32_t bit = UINT32_C(1) << 30, root = 0;
        while (bit > n)
                bit >>= 2;
        while (bit) {
                if (n >= root + bit) {
                        n -= root + bit;
                        root = (root >> 1) + bit;
                }
                else
                        root >>= 1;
                bit >>= 2;
        }
        return root;
}
static inline uint16_t
foamc_f16_sqrt(uint16_t a)
{
        int      e = 0;
        uint32_t sig, n, q;
        if (foamc_f16_nan(a))
                return foamc_f16_qnan();
        if (foamc_f16_zero(a))
                return a;
        if (foamc_f16_sign(a))
                return foamc_f16_qnan();
        if (foamc_f16_inf(a))
                return a;
        sig = foamc_f16_unpack(a, &e) >> 3;
        if (e % 2) {
                sig <<= 1;
                --e;
        }
        n = sig << 16;
        q = foamc_f16_isqrt(n);
        if (q * q != n)
                q |= 1u;
        return foamc_f16_round_pack(0, e / 2, q);
}
static inline int
foamc_f16_cmp(uint16_t a, uint16_t b, int *unordered)
{
        if (unordered)
                *unordered = foamc_f16_nan(a) || foamc_f16_nan(b);
        if (foamc_f16_nan(a) || foamc_f16_nan(b))
                return 0;
        if (foamc_f16_zero(a) && foamc_f16_zero(b))
                return 0;
        if (a == b)
                return 0;
        if (foamc_f16_sign(a) != foamc_f16_sign(b))
                return foamc_f16_sign(a) ? -1 : 1;
        return foamc_f16_sign(a) ? (a > b ? -1 : 1) : (a < b ? -1 : 1);
}
static inline int
foamc_f16_is_negative(uint16_t a)
{
        return !foamc_f16_nan(a) && !foamc_f16_zero(a) && foamc_f16_sign(a);
}
static inline int
foamc_f16_is_positive(uint16_t a)
{
        return !foamc_f16_nan(a) && !foamc_f16_zero(a) && !foamc_f16_sign(a);
}
static inline int
foamc_f16_classify(uint16_t a)
{
        unsigned e = foamc_f16_exp(a), f = foamc_f16_frac(a);
        if (e == 0)
                return f ? FOAMC_FLOAT_CLASS_SUBNORMAL : FOAMC_FLOAT_CLASS_ZERO;
        if (e != 31)
                return FOAMC_FLOAT_CLASS_NORMAL;
        return f ? FOAMC_FLOAT_CLASS_NAN : FOAMC_FLOAT_CLASS_INFINITY;
}
static inline uint16_t
foamc_f16_minmax(uint16_t a, uint16_t b, int maximum)
{
        int ca = foamc_f16_classify(a), cb = foamc_f16_classify(b), c;
        if (ca == FOAMC_FLOAT_CLASS_NAN)
                return cb == FOAMC_FLOAT_CLASS_NAN ? foamc_f16_qnan() : b;
        if (cb == FOAMC_FLOAT_CLASS_NAN)
                return a;
        if (foamc_f16_zero(a) && foamc_f16_zero(b))
                return (uint16_t) ((maximum ? (a & b) : (a | b)) &
                                   UINT16_C(0x8000));
        c = foamc_f16_cmp(a, b, (int *) 0);
        return (maximum ? (c >= 0) : (c <= 0)) ? a : b;
}
static inline int
foamc_f16_is_finite(uint16_t a)
{
        return foamc_f16_exp(a) != 31u;
}
static inline unsigned
foamc_f16_signbit(uint16_t a)
{
        return foamc_f16_sign(a);
}
static inline uint16_t
foamc_f16_next(uint16_t a)
{
        if (foamc_f16_nan(a) || a == UINT16_C(0x7c00))
                return a;
        if (foamc_f16_zero(a))
                return UINT16_C(1);
        return (uint16_t) (foamc_f16_sign(a) ? a - 1u : a + 1u);
}
static inline uint16_t
foamc_f16_prev(uint16_t a)
{
        if (foamc_f16_nan(a) || a == UINT16_C(0xfc00))
                return a;
        if (foamc_f16_zero(a))
                return UINT16_C(0x8001);
        return (uint16_t) (foamc_f16_sign(a) ? a + 1u : a - 1u);
}
static inline uint16_t
foamc_f16_min_val(void)
{
        return UINT16_C(0xfbff);
}
static inline uint16_t
foamc_f16_max_val(void)
{
        return UINT16_C(0x7bff);
}
static inline uint16_t
foamc_f16_eps(void)
{
        return UINT16_C(0x1400);
}
static inline uint16_t
foamc_f16_min_norm(void)
{
        return UINT16_C(0x0400);
}
static inline uint16_t
foamc_f16_zero_value(void)
{
        return UINT16_C(0);
}
static inline uint16_t
foamc_f16_one(void)
{
        return UINT16_C(0x3c00);
}
static inline uint16_t
foamc_f16_neg_zero(void)
{
        return UINT16_C(0x8000);
}
static inline uint16_t
foamc_f16_neg_one(void)
{
        return UINT16_C(0xbc00);
}
#endif
