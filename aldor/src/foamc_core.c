/*****************************************************************************
 *
 * foamc_core.c: Implementation of the shared FOAM primitive kernel.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

#include "platform.h"
#include "foamc_core.h"
#include "foamc_float.h"
#include "foamc_float128.h"
#include "foamc_char.h"
#include <float.h>
#include <math.h>
#include <stddef.h>
#include <string.h>

int
foamc_valid_width(unsigned w)
{
        return w && w <= 128 && !(w & (w - 1));
}
foamc_bits128
foamc_make(uint64_t lo, uint64_t hi)
{
        foamc_bits128 v = {lo, hi};
        return v;
}
foamc_bits128
foamc_mask(unsigned w)
{
        if (!w)
                return foamc_make(0, 0);
        if (w < 64)
                return foamc_make((UINT64_C(1) << w) - 1, 0);
        if (w == 64)
                return foamc_make(UINT64_MAX, 0);
        if (w < 128)
                return foamc_make(UINT64_MAX, (UINT64_C(1) << (w - 64)) - 1);
        return foamc_make(UINT64_MAX, UINT64_MAX);
}
foamc_bits128
foamc_normalize(foamc_bits128 x, unsigned w)
{
        foamc_bits128 m = foamc_mask(w);
        return foamc_make(x.lo & m.lo, x.hi & m.hi);
}
int
foamc_equal(foamc_bits128 a, foamc_bits128 b)
{
        return a.lo == b.lo && a.hi == b.hi;
}
static int
cmpu(foamc_bits128 a, foamc_bits128 b)
{
        if (a.hi != b.hi)
                return a.hi > b.hi ? 1 : -1;
        return (a.lo > b.lo) - (a.lo < b.lo);
}
static unsigned
testbit(foamc_bits128 a, unsigned i)
{
        return i < 64 ? (unsigned) ((a.lo >> i) & 1u)
                      : (unsigned) ((a.hi >> (i - 64)) & 1u);
}
static foamc_bits128
setbit(foamc_bits128 a, unsigned i)
{
        if (i < 64)
                a.lo |= UINT64_C(1) << i;
        else
                a.hi |= UINT64_C(1) << (i - 64);
        return a;
}
static unsigned
foamc_isnegative(foamc_bits128 a, unsigned w)
{
        return testbit(a, w - 1);
}
int
foamc_compare(foamc_bits128 a, foamc_bits128 b, unsigned w, foamc_signedness sg)
{
        if (!foamc_valid_width(w))
                return 0; /* caller validates widths */
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        if (sg == FOAMC_SIGNED &&
            foamc_isnegative(a, w) != foamc_isnegative(b, w))
                return foamc_isnegative(a, w) ? -1 : 1;
        return cmpu(a, b);
}
static foamc_bits128
addfull(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 v;
        v.lo = a.lo + b.lo;
        v.hi = a.hi + b.hi + (v.lo < a.lo);
        return v;
}
static foamc_bits128
subfull(foamc_bits128 a, foamc_bits128 b)
{
        foamc_bits128 v;
        v.lo = a.lo - b.lo;
        v.hi = a.hi - b.hi - (a.lo < b.lo);
        return v;
}
foamc_bits128
foamc_negate(foamc_bits128 x, unsigned w)
{
        return foamc_normalize(
                addfull(foamc_make(~x.lo, ~x.hi), foamc_make(1, 0)), w);
}
foamc_bits128
foamc_bit_not(foamc_bits128 a, unsigned w)
{
        return foamc_normalize(foamc_make(~a.lo, ~a.hi), w);
}
foamc_bits128
foamc_bit_and(foamc_bits128 a, foamc_bits128 b, unsigned w)
{
        return foamc_normalize(foamc_make(a.lo & b.lo, a.hi & b.hi), w);
}
foamc_bits128
foamc_bit_or(foamc_bits128 a, foamc_bits128 b, unsigned w)
{
        return foamc_normalize(foamc_make(a.lo | b.lo, a.hi | b.hi), w);
}
foamc_bits128
foamc_bit_xor(foamc_bits128 a, foamc_bits128 b, unsigned w)
{
        return foamc_normalize(foamc_make(a.lo ^ b.lo, a.hi ^ b.hi), w);
}
static foamc_bits128
shl128(foamc_bits128 a, unsigned n)
{
        if (n >= 128)
                return foamc_make(0, 0);
        if (n >= 64)
                return foamc_make(0, n == 64 ? a.lo : a.lo << (n - 64));
        if (!n)
                return a;
        return foamc_make(a.lo << n, (a.hi << n) | (a.lo >> (64 - n)));
}
static foamc_bits128
shr128(foamc_bits128 a, unsigned n)
{
        if (n >= 128)
                return foamc_make(0, 0);
        if (n >= 64)
                return foamc_make(n == 64 ? a.hi : a.hi >> (n - 64), 0);
        if (!n)
                return a;
        return foamc_make((a.lo >> n) | (a.hi << (64 - n)), a.hi >> n);
}
foamc_bits128
foamc_shl(foamc_bits128 a, unsigned n, unsigned w)
{
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        return foamc_normalize(shl128(foamc_normalize(a, w), n), w);
}
foamc_bits128
foamc_shr(foamc_bits128 a, unsigned n, unsigned w)
{
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        return foamc_normalize(shr128(foamc_normalize(a, w), n), w);
}
foamc_bits128
foamc_sar(foamc_bits128 a, unsigned n, unsigned w)
{
        foamc_bits128 m;
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        a = foamc_normalize(a, w);
        if (!foamc_isnegative(a, w))
                return foamc_shr(a, n, w);
        if (n >= w)
                return foamc_mask(w);
        m = foamc_shl(foamc_mask(w), w - n, w);
        return foamc_bit_or(foamc_shr(a, n, w), m, w);
}

foamc_bits128
foamc_integer_mul2n(foamc_bits128 a, uint64_t n, unsigned w)
{
        return n >= w ? foamc_make(0, 0) : foamc_shl(a, (unsigned) n, w);
}
foamc_bits128
foamc_integer_quo2n(foamc_bits128 a, uint64_t n, unsigned w,
                    foamc_signedness sign)
{
        int negative;
        if (n >= w)
                return foamc_make(0, 0);
        a = foamc_normalize(a, w);
        negative = sign == FOAMC_SIGNED && foamc_isnegative(a, w);
        if (negative)
                a = foamc_negate(a, w);
        a = foamc_shr(a, (unsigned) n, w);
        return negative ? foamc_negate(a, w) : a;
}
foamc_bits128
foamc_rotl(foamc_bits128 a, unsigned n, unsigned w)
{
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        n %= w;
        return foamc_bit_or(foamc_shl(a, n, w), foamc_shr(a, n ? w - n : 0, w),
                            w);
}
foamc_bits128
foamc_rotr(foamc_bits128 a, unsigned n, unsigned w)
{
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        n %= w;
        return foamc_bit_or(foamc_shr(a, n, w), foamc_shl(a, n ? w - n : 0, w),
                            w);
}
foamc_bits128
foamc_bits_shl_count(foamc_bits128 a, uint64_t n, unsigned w)
{
        return !foamc_valid_width(w) || n >= w ? foamc_make(0, 0)
                                               : foamc_shl(a, (unsigned) n, w);
}
foamc_bits128
foamc_bits_shr_count(foamc_bits128 a, uint64_t n, unsigned w)
{
        return !foamc_valid_width(w) || n >= w ? foamc_make(0, 0)
                                               : foamc_shr(a, (unsigned) n, w);
}
foamc_bits128
foamc_bits_rotl_count(foamc_bits128 a, uint64_t n, unsigned w)
{
        return !foamc_valid_width(w) ? foamc_make(0, 0)
                                     : foamc_rotl(a, (unsigned) (n % w), w);
}
foamc_bits128
foamc_bits_rotr_count(foamc_bits128 a, uint64_t n, unsigned w)
{
        return !foamc_valid_width(w) ? foamc_make(0, 0)
                                     : foamc_rotr(a, (unsigned) (n % w), w);
}
foamc_bits128
foamc_reverse_bits(foamc_bits128 a, unsigned w)
{
        foamc_bits128 out;
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        a = foamc_normalize(a, w);
        out = foamc_make(machine_reverse64(a.hi), machine_reverse64(a.lo));
        return foamc_normalize(shr128(out, 128 - w), w);
}
foamc_status
foamc_reverse_bytes(foamc_bits128 a, unsigned w, foamc_bits128 *out)
{
        foamc_bits128 v = foamc_make(0, 0);
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w) || w < 8)
                return FOAMC_BAD_WIDTH;
        a = foamc_normalize(a, w);
        if (w == 128)
                v = foamc_make(machine_bswap64(a.hi), machine_bswap64(a.lo));
        else
                v = foamc_make(w == 64 ? machine_bswap64(a.lo)
                                       : machine_bswap64(a.lo) >> (64 - w),
                               0);
        *out = v;
        return FOAMC_OK;
}
foamc_bits128
foamc_compress(foamc_bits128 a, foamc_bits128 m, unsigned w)
{
        uint64_t lo, hi;
        unsigned n;
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        m = foamc_normalize(m, w);
        lo = machine_compress64(a.lo, m.lo);
        hi = machine_compress64(a.hi, m.hi);
        n = machine_popcount64(m.lo);
        return n == 64 ? foamc_make(lo, hi)
                       : foamc_make(lo | (hi << n), n ? hi >> (64 - n) : 0);
}
foamc_bits128
foamc_expand(foamc_bits128 a, foamc_bits128 m, unsigned w)
{
        uint64_t hi;
        unsigned n;
        if (!foamc_valid_width(w))
                return foamc_make(0, 0);
        m = foamc_normalize(m, w);
        n = machine_popcount64(m.lo);
        hi = n == 64 ? a.hi : (n ? ((a.lo >> n) | (a.hi << (64 - n))) : a.lo);
        return foamc_make(machine_expand64(a.lo, m.lo),
                          machine_expand64(hi, m.hi));
}
foamc_status
foamc_extract(foamc_bits128 x, unsigned w, unsigned start, unsigned count,
              foamc_bits128 *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (start > w)
                return FOAMC_BAD_ARGUMENT;
        if (count > w - start)
                count = w - start;
        *out = foamc_bit_and(foamc_shr(x, start, w), foamc_mask(count), w);
        return FOAMC_OK;
}
foamc_status
foamc_insert(foamc_bits128 x, foamc_bits128 src, unsigned w, unsigned start,
             unsigned count, foamc_bits128 *out)
{
        foamc_bits128 m;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (start > w)
                return FOAMC_BAD_ARGUMENT;
        if (count > w - start)
                count = w - start;
        m = foamc_shl(foamc_mask(count), start, w);
        *out = foamc_bit_or(foamc_bit_and(x, foamc_bit_not(m, w), w),
                            foamc_bit_and(foamc_shl(src, start, w), m, w), w);
        return FOAMC_OK;
}
foamc_status
foamc_concat(foamc_bits128 hi, foamc_bits128 lo, unsigned w, foamc_bits128 *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w) || w > 64)
                return FOAMC_BAD_WIDTH;
        *out = foamc_bit_or(foamc_shl(hi, w, 2 * w), foamc_normalize(lo, w),
                            2 * w);
        return FOAMC_OK;
}
unsigned
foamc_popcount(foamc_bits128 a, unsigned w)
{
        a = foamc_normalize(a, w);
        return machine_popcount64(a.lo) + machine_popcount64(a.hi);
}
unsigned
foamc_clz(foamc_bits128 a, unsigned w)
{
        if (!foamc_valid_width(w))
                return 0;
        a = foamc_normalize(a, w);
        if (w <= 64)
                return a.lo ? machine_clz64(a.lo) - (64 - w) : w;
        if (a.hi)
                return machine_clz64(a.hi);
        return a.lo ? 64 + machine_clz64(a.lo) : w;
}
unsigned
foamc_ctz(foamc_bits128 a, unsigned w)
{
        if (!foamc_valid_width(w))
                return 0;
        a = foamc_normalize(a, w);
        if (a.lo)
                return machine_ctz64(a.lo);
        if (w <= 64)
                return w;
        return a.hi ? 64 + machine_ctz64(a.hi) : w;
}
static foamc_bits128
signed_min(unsigned w)
{
        return setbit(foamc_make(0, 0), w - 1);
}
static foamc_bits128
signed_max(unsigned w)
{
        return foamc_bit_not(signed_min(w), w);
}
/* Carries/borrows at arbitrary width, independent of host's integer promotion. */
static int
addcarry(foamc_bits128 a, foamc_bits128 b, foamc_bits128 res, unsigned w)
{
        if (w < 128)
                return (int) testbit(addfull(a, b), w);
        return res.hi < a.hi || (res.hi == a.hi && res.lo < a.lo);
}
static int
subborrow(foamc_bits128 a, foamc_bits128 b)
{
        return cmpu(a, b) < 0;
}
static foamc_status
addsub(foamc_bits128 a, foamc_bits128 b, unsigned w, foamc_signedness sg,
       foamc_arithmetic_mode mode, foamc_arithmetic_result *out, int sub)
{
        foamc_bits128 r;
        int           overflow;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (mode > FOAMC_CHECKED || sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        r = foamc_normalize(sub ? subfull(a, b) : addfull(a, b), w);
        if (sg == FOAMC_UNSIGNED)
                overflow = sub ? subborrow(a, b) : addcarry(a, b, r, w);
        else {
                unsigned sa = foamc_isnegative(a, w),
                         sb = foamc_isnegative(b, w),
                         sr = foamc_isnegative(r, w);
                overflow =
                        sub ? (sa != sb && sr != sa) : (sa == sb && sr != sa);
        }
        out->overflow = (unsigned) overflow;
        if (overflow && mode == FOAMC_SATURATE) {
                if (sg == FOAMC_UNSIGNED)
                        r = sub ? foamc_make(0, 0) : foamc_mask(w);
                else
                        r = foamc_isnegative(a, w) ? signed_min(w)
                                                   : signed_max(w);
        }
        out->value = r;
        return FOAMC_OK;
}
foamc_status
foamc_integer_add(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness s, foamc_arithmetic_mode m,
                  foamc_arithmetic_result *out)
{
        return addsub(a, b, w, s, m, out, 0);
}
foamc_status
foamc_integer_sub(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness s, foamc_arithmetic_mode m,
                  foamc_arithmetic_result *out)
{
        return addsub(a, b, w, s, m, out, 1);
}
foamc_status
foamc_integer_neg(foamc_bits128 a, unsigned w, foamc_signedness sg,
                  foamc_arithmetic_mode mode, foamc_arithmetic_result *out)
{
        int overflow;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED || mode > FOAMC_CHECKED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        if (sg == FOAMC_UNSIGNED && mode != FOAMC_WRAP)
                return FOAMC_UNSUPPORTED;
        overflow = (sg == FOAMC_SIGNED && foamc_equal(a, signed_min(w)));
        out->overflow = (unsigned) overflow;
        out->value = (overflow && mode == FOAMC_SATURATE) ? signed_max(w)
                                                          : foamc_negate(a, w);
        return FOAMC_OK;
}
foamc_status
foamc_integer_abs(foamc_bits128 a, unsigned w, foamc_signedness sg,
                  foamc_arithmetic_mode mode, foamc_arithmetic_result *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED || mode > FOAMC_CHECKED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        if (sg == FOAMC_UNSIGNED) {
                out->value = a;
                out->overflow = 0;
                return FOAMC_OK;
        }
        if (!foamc_isnegative(a, w)) {
                out->value = a;
                out->overflow = 0;
                return FOAMC_OK;
        }
        return foamc_integer_neg(a, w, FOAMC_SIGNED, mode, out);
}
/* Full product in 8x32-bit limbs. Accumulator bound is exactly UINT64_MAX.
 * This avoids __int128, heap allocation, platform intrinsics and signed UB. */
static void
mul256(foamc_bits128 a, foamc_bits128 b, uint32_t product[8])
{
        uint32_t x[4], y[4];
        unsigned i, j;
        x[0] = (uint32_t) a.lo;
        x[1] = (uint32_t) (a.lo >> 32);
        x[2] = (uint32_t) a.hi;
        x[3] = (uint32_t) (a.hi >> 32);
        y[0] = (uint32_t) b.lo;
        y[1] = (uint32_t) (b.lo >> 32);
        y[2] = (uint32_t) b.hi;
        y[3] = (uint32_t) (b.hi >> 32);
        memset(product, 0, 8 * sizeof(uint32_t));
        for (i = 0; i < 4; ++i) {
                uint64_t carry = 0;
                for (j = 0; j < 4; ++j) {
                        uint64_t q =
                                (uint64_t) x[i] * y[j] + product[i + j] + carry;
                        product[i + j] = (uint32_t) q;
                        carry = q >> 32;
                }
                product[i + 4] = (uint32_t) carry;
        }
}
static void
neg256(uint32_t limbs[8])
{
        unsigned i;
        uint64_t carry = 1;
        for (i = 0; i < 8; ++i) {
                uint64_t x = (uint64_t) (~limbs[i]) + carry;
                limbs[i] = (uint32_t) x;
                carry = x >> 32;
        }
}
static foamc_bits128
low256(const uint32_t p[8])
{
        return foamc_make((uint64_t) p[0] | ((uint64_t) p[1] << 32),
                          (uint64_t) p[2] | ((uint64_t) p[3] << 32));
}
static int
extension_matches(const uint32_t p[8], unsigned w, int sg)
{
        foamc_bits128 low = foamc_normalize(low256(p), w);
        unsigned      i, negative = (unsigned) (sg && foamc_isnegative(low, w));
        for (i = 0; i < 8; ++i) {
                unsigned start = i * 32;
                uint32_t m =
                        start >= w
                                ? 0u
                                : (w - start >= 32
                                           ? UINT32_MAX
                                           : (UINT32_C(1) << (w - start)) - 1u);
                uint32_t desired = negative ? ~m : 0u;
                if ((p[i] & ~m) != desired)
                        return 0;
        }
        return 1;
}
foamc_status
foamc_integer_mul(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness sg, foamc_arithmetic_mode mode,
                  foamc_arithmetic_result *out)
{
        uint32_t      p[8];
        foamc_bits128 result;
        int           negative = 0, overflow;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (mode > FOAMC_CHECKED || sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        if (sg == FOAMC_SIGNED) {
                int na = foamc_isnegative(a, w), nb = foamc_isnegative(b, w);
                negative = na != nb;
                if (na)
                        a = foamc_negate(a, w);
                if (nb)
                        b = foamc_negate(b, w);
        }
        mul256(a, b, p);
        if (negative)
                neg256(p);
        result = foamc_normalize(low256(p), w);
        overflow = !extension_matches(p, w, sg == FOAMC_SIGNED);
        out->overflow = (unsigned) overflow;
        if (overflow && mode == FOAMC_SATURATE) {
                if (sg == FOAMC_UNSIGNED)
                        result = foamc_mask(w);
                else
                        result = negative ? signed_min(w) : signed_max(w);
        }
        out->value = result;
        return FOAMC_OK;
}
static void
divu(foamc_bits128 a, foamc_bits128 b, foamc_bits128 *q, foamc_bits128 *r)
{
        unsigned      i;
        foamc_bits128 quotient = foamc_make(0, 0), remainder = foamc_make(0, 0);
        /* Remainder potentially needs one extra bit, but processing most-significant
     * first guarantees r < divisor before each step. Handle the 129th bit via
     * carry on doubling; subtraction then restores the 128-bit representation. */
        for (i = 128; i > 0; --i) {
                unsigned carry = (unsigned) (remainder.hi >> 63);
                remainder = shl128(remainder, 1);
                remainder.lo |= testbit(a, i - 1);
                if (carry || cmpu(remainder, b) >= 0) {
                        remainder = subfull(remainder, b);
                        quotient = setbit(quotient, i - 1);
                }
        }
        *q = quotient;
        *r = remainder;
}
foamc_status
foamc_integer_div(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness sg, foamc_div_result *out)
{
        foamc_bits128 qa, rb;
        unsigned      sa = 0, sb = 0;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        if (foamc_equal(b, foamc_make(0, 0)))
                return FOAMC_DIVIDE_BY_ZERO;
        if (sg == FOAMC_SIGNED) {
                sa = foamc_isnegative(a, w);
                sb = foamc_isnegative(b, w);
                if (sa && foamc_equal(a, signed_min(w)) &&
                    foamc_equal(b, foamc_mask(w)))
                        return FOAMC_OVERFLOW;
                if (sa)
                        a = foamc_negate(a, w);
                if (sb)
                        b = foamc_negate(b, w);
        }
        if (w <= 64 && !a.hi && !b.hi) {
                qa = foamc_make(a.lo / b.lo, 0);
                rb = foamc_make(a.lo % b.lo, 0);
        }
        else
                divu(a, b, &qa, &rb);
        if (sa != sb)
                qa = foamc_negate(qa, w);
        if (sa)
                rb = foamc_negate(rb, w);
        out->quotient = foamc_normalize(qa, w);
        out->remainder = foamc_normalize(rb, w);
        return FOAMC_OK;
}
foamc_status
foamc_integer_mod(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness sg, foamc_bits128 *out)
{
        foamc_bits128 qa, rb;
        unsigned      sa = 0, sb = 0;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        if (foamc_equal(b, foamc_make(0, 0)))
                return FOAMC_DIVIDE_BY_ZERO;
        if (sg == FOAMC_SIGNED) {
                sa = foamc_isnegative(a, w);
                sb = foamc_isnegative(b, w);
                if (sa)
                        a = foamc_negate(a, w);
                if (sb)
                        b = foamc_negate(b, w);
        }
        if (w <= 64 && !a.hi && !b.hi)
                rb = foamc_make(a.lo % b.lo, 0);
        else
                divu(a, b, &qa, &rb);
        if (sa && !foamc_equal(rb, foamc_make(0, 0)))
                rb = subfull(b, rb);
        *out = foamc_normalize(rb, w);
        return FOAMC_OK;
}
foamc_bits128
foamc_zero_extend(foamc_bits128 a, unsigned sw, unsigned dw)
{
        return foamc_normalize(foamc_normalize(a, sw), dw);
}
foamc_bits128
foamc_sign_extend(foamc_bits128 a, unsigned sw, unsigned dw)
{
        foamc_bits128 m;
        if (!foamc_valid_width(sw) || !foamc_valid_width(dw) || sw > dw)
                return foamc_make(0, 0);
        a = foamc_normalize(a, sw);
        if (!foamc_isnegative(a, sw))
                return a;
        m = foamc_mask(dw);
        return foamc_bit_or(a, foamc_bit_xor(m, foamc_mask(sw), dw), dw);
}
foamc_status
foamc_int_to_nat_sat(foamc_bits128 a, unsigned w, foamc_bits128 *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        a = foamc_normalize(a, w);
        *out = foamc_isnegative(a, w) ? foamc_make(0, 0) : a;
        return FOAMC_OK;
}
foamc_status
foamc_nat_to_int_sat(foamc_bits128 a, unsigned w, foamc_bits128 *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        a = foamc_normalize(a, w);
        *out = foamc_isnegative(a, w) ? signed_max(w) : a;
        return FOAMC_OK;
}

/* Integer magnitudes follow the finite two's-complement interpretation. */
foamc_status
foamc_integer_gcd(foamc_bits128 a, foamc_bits128 b, unsigned w,
                  foamc_signedness sg, foamc_bits128 *out)
{
        foamc_bits128 q, r;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        b = foamc_normalize(b, w);
        if (sg == FOAMC_SIGNED) {
                if (foamc_isnegative(a, w))
                        a = foamc_negate(a, w);
                if (foamc_isnegative(b, w))
                        b = foamc_negate(b, w);
        }
        while (!foamc_equal(b, foamc_make(0, 0))) {
                divu(a, b, &q, &r);
                a = b;
                b = r;
        }
        /* gcd(INT_MIN,0) may have no signed positive representation;
     * return its exact magnitude bit pattern and let the signed caller decide. */
        *out = a;
        return FOAMC_OK;
}
foamc_status
foamc_integer_length(foamc_bits128 a, unsigned w, foamc_signedness sg,
                     unsigned *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        a = foamc_normalize(a, w);
        if (sg == FOAMC_SIGNED && foamc_isnegative(a, w))
                a = foamc_negate(a, w);
        *out = w - foamc_clz(a, w);
        return FOAMC_OK;
}
/* Compare/reduce with exact 128-bit arithmetic, without compiler extensions. */
static foamc_bits128
reduce128(foamc_bits128 a, foamc_bits128 m)
{
        foamc_bits128 q, r;
        divu(a, m, &q, &r);
        return r;
}
static foamc_bits128
addmod128(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m)
{
        /* 0 <= a,b < m, no overflow in m-b, even when m=2^128-1. */
        foamc_bits128 margin = subfull(m, b);
        return cmpu(a, margin) >= 0 ? subfull(a, margin) : addfull(a, b);
}
static foamc_bits128
submod128(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m)
{
        return cmpu(a, b) >= 0 ? subfull(a, b) : subfull(m, subfull(b, a));
}
static foamc_bits128
mulmod128(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m)
{
        foamc_bits128 r = foamc_make(0, 0);
        while (!foamc_equal(b, foamc_make(0, 0))) {
                if (b.lo & 1)
                        r = addmod128(r, a, m);
                b = shr128(b, 1);
                if (b.lo || b.hi)
                        a = addmod128(a, a, m);
        }
        return r;
}
static foamc_status
valid_mod(foamc_bits128 m, unsigned w)
{
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        if (foamc_equal(m, foamc_make(0, 0)))
                return FOAMC_DIVIDE_BY_ZERO;
        /* The FOAM modulus-one convention has not yet been decided. */
        if (foamc_equal(m, foamc_make(1, 0)))
                return FOAMC_UNSUPPORTED;
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_neg(foamc_bits128 a, foamc_bits128 m, unsigned w,
                   foamc_bits128 *out)
{
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        a = reduce128(foamc_normalize(a, w), m);
        *out = foamc_equal(a, foamc_make(0, 0)) ? a : subfull(m, a);
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_add(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m,
                   unsigned w, foamc_bits128 *out)
{
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        a = reduce128(foamc_normalize(a, w), m);
        b = reduce128(foamc_normalize(b, w), m);
        *out = addmod128(a, b, m);
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_sub(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m,
                   unsigned w, foamc_bits128 *out)
{
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        a = reduce128(foamc_normalize(a, w), m);
        b = reduce128(foamc_normalize(b, w), m);
        *out = submod128(a, b, m);
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_mul(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m,
                   unsigned w, foamc_bits128 *out)
{
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        a = reduce128(foamc_normalize(a, w), m);
        b = reduce128(foamc_normalize(b, w), m);
        *out = mulmod128(a, b, m);
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_inv(foamc_bits128 a, foamc_bits128 m, unsigned w,
                   foamc_bits128 *out)
{
        foamc_bits128 r, nr, t = foamc_make(0, 0), nt = foamc_make(1, 0);
        foamc_status  s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        r = m;
        nr = reduce128(foamc_normalize(a, w), m);
        while (!foamc_equal(nr, foamc_make(0, 0))) {
                foamc_bits128 q, rem, prod, next;
                divu(r, nr, &q, &rem);
                prod = mulmod128(reduce128(q, m), nt, m);
                next = submod128(t, prod, m);
                r = nr;
                nr = rem;
                t = nt;
                nt = next;
        }
        if (!foamc_equal(r, foamc_make(1, 0)))
                return FOAMC_NOT_INVERTIBLE;
        *out = t;
        return FOAMC_OK;
}
foamc_status
foamc_bits_mod_div(foamc_bits128 a, foamc_bits128 b, foamc_bits128 m,
                   unsigned w, foamc_bits128 *out)
{
        foamc_bits128 inv;
        foamc_status  s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        s = foamc_bits_mod_inv(b, m, w, &inv);
        return s == FOAMC_OK ? foamc_bits_mod_mul(a, inv, m, w, out) : s;
}
foamc_status
foamc_bits_mod_pow(foamc_bits128 a, foamc_bits128 e, foamc_bits128 m,
                   unsigned w, foamc_bits128 *out)
{
        foamc_bits128 r = foamc_make(1, 0);
        foamc_status  s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        m = foamc_normalize(m, w);
        s = valid_mod(m, w);
        if (s != FOAMC_OK)
                return s;
        a = reduce128(foamc_normalize(a, w), m);
        e = foamc_normalize(e, w);
        while (!foamc_equal(e, foamc_make(0, 0))) {
                if (e.lo & 1)
                        r = mulmod128(r, a, m);
                e = shr128(e, 1);
                if (e.lo || e.hi)
                        a = mulmod128(a, a, m);
        }
        *out = r;
        return FOAMC_OK;
}
/* Preserve the published C symbols; both paths share the header kernels. */
foamc_word_pair
foamc_word_addstep(uint64_t a, uint64_t b, uint64_t cin)
{
        return foamc_word_addstep_value(a, b, cin);
}
foamc_word_pair
foamc_word_substep(uint64_t a, uint64_t b, uint64_t bin)
{
        return foamc_word_substep_value(a, b, bin);
}
foamc_word_pair
foamc_word_shift(uint64_t hi, uint64_t lo, unsigned n, int direction,
                 int arithmetic)
{
        /* 128-bit concatenation, right direction=0, left direction=1. */
        foamc_bits128   v = foamc_make(lo, hi);
        foamc_word_pair r;
        if (direction)
                v = shl128(v, n);
        else if (arithmetic) {
                unsigned neg = hi >> 63;
                if (n >= 128)
                        v = neg ? foamc_mask(128) : foamc_make(0, 0);
                else if (neg && n)
                        v = foamc_bit_or(shr128(v, n),
                                         shl128(foamc_mask(128), 128 - n), 128);
                else
                        v = shr128(v, n);
        }
        else
                v = shr128(v, n);
        r.low = v.lo;
        r.high = v.hi;
        return r;
}

static uint64_t
addmod64(uint64_t a, uint64_t b, uint64_t m)
{
        /* Preconditions: a,b < m, m > 0. */
        return a >= m - b ? a - (m - b) : a + b;
}
static uint64_t
submod64(uint64_t a, uint64_t b, uint64_t m)
{
        return a >= b ? a - b : m - (b - a);
}
static uint64_t
mulmod64(uint64_t a, uint64_t b, uint64_t m)
{
        uint64_t v = 0;
        while (b) {
                if (b & 1)
                        v = addmod64(v, a, m);
                b >>= 1;
                if (b)
                        a = addmod64(a, a, m);
        }
        return v;
}
foamc_status
foamc_mod_neg(uint64_t a, uint64_t m, uint64_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        a %= m;
        *out = a ? m - a : 0;
        return FOAMC_OK;
}
foamc_status
foamc_mod_add(uint64_t a, uint64_t b, uint64_t m, uint64_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        *out = addmod64(a % m, b % m, m);
        return FOAMC_OK;
}
foamc_status
foamc_mod_sub(uint64_t a, uint64_t b, uint64_t m, uint64_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        *out = submod64(a % m, b % m, m);
        return FOAMC_OK;
}
foamc_status
foamc_mod_mul(uint64_t a, uint64_t b, uint64_t m, uint64_t *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        *out = mulmod64(a % m, b % m, m);
        return FOAMC_OK;
}
foamc_status
foamc_mod_inv(uint64_t a, uint64_t m, uint64_t *out)
{
        uint64_t r, newr, t = 0, newt = 1;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        r = m;
        newr = a % m;
        newt %= m;
        /* Coefficients are kept modulo m, avoiding signed-width overflow. */
        while (newr) {
                uint64_t q = r / newr, next_r = r % newr;
                uint64_t next_t = submod64(t, mulmod64(q % m, newt, m), m);
                r = newr;
                newr = next_r;
                t = newt;
                newt = next_t;
        }
        if (r != 1)
                return FOAMC_NOT_INVERTIBLE;
        *out = t;
        return FOAMC_OK;
}
foamc_status
foamc_mod_div(uint64_t a, uint64_t b, uint64_t m, uint64_t *out)
{
        uint64_t     inverse;
        foamc_status s = foamc_mod_inv(b, m, &inverse);
        return s == FOAMC_OK ? foamc_mod_mul(a, inverse, m, out) : s;
}
foamc_status
foamc_mod_pow(uint64_t base, uint64_t exponent, uint64_t m, uint64_t *out)
{
        uint64_t result;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!m)
                return FOAMC_DIVIDE_BY_ZERO;
        if (m == 1)
                return FOAMC_UNSUPPORTED;
        base %= m;
        result = 1 % m;
        while (exponent) {
                if (exponent & 1)
                        result = mulmod64(result, base, m);
                exponent >>= 1;
                if (exponent)
                        base = mulmod64(base, base, m);
        }
        *out = result;
        return FOAMC_OK;
}
/* External ABI and interpreter use the same exact kernels as generated C. */
foamc_word_pair
foamc_word_mul(uint64_t a, uint64_t b)
{
        return foamc_word_mul_value(a, b);
}
foamc_word_pair
foamc_word_muladd(uint64_t a, uint64_t b, uint64_t c, uint64_t cin)
{
        return foamc_word_muladd_value(a, b, c, cin);
}
foamc_status
foamc_word_divhilo(uint64_t hi, uint64_t lo, uint64_t d,
                   foamc_word_div_result *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!d)
                return FOAMC_DIVIDE_BY_ZERO;
        if (d == 1) {
                out->low = lo;
                out->high = hi;
                out->remainder = 0;
                return FOAMC_OK;
        }
        out->high = hi / d;
        out->low = machine_divstep64(hi % d, lo, d, &out->remainder);
        return FOAMC_OK;
}
foamc_status
foamc_word_divstep(uint64_t hi, uint64_t lo, uint64_t d,
                   foamc_word_step_result *out)
{
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        if (!d)
                return FOAMC_DIVIDE_BY_ZERO;
        if (hi >= d)
                return FOAMC_BAD_ARGUMENT;
        if (d == 1) {
                out->quotient = lo;
                out->remainder = 0;
                return FOAMC_OK;
        }
        out->quotient = machine_divstep64(hi, lo, d, &out->remainder);
        return FOAMC_OK;
}

uint32_t
foamc_float32_bitcast_bits(float x)
{
        return foamc_f32_bits(x);
}
uint64_t
foamc_float64_bitcast_bits(double x)
{
        return foamc_f64_bits(x);
}
float
foamc_bits32_bitcast_float(uint32_t x)
{
        return foamc_f32_from_bits(x);
}
double
foamc_bits64_bitcast_float(uint64_t x)
{
        return foamc_f64_from_bits(x);
}
static unsigned
round_increment(unsigned halfway, unsigned sticky, unsigned odd,
                unsigned negative, foamc_rounding_mode rounding)
{
        if (rounding == FOAMC_ROUND_NEAREST)
                return halfway && (sticky || odd);
        if (rounding == FOAMC_ROUND_UP)
                return !negative && (halfway || sticky);
        if (rounding == FOAMC_ROUND_DOWN)
                return negative && (halfway || sticky);
        return 0;
}
static uint64_t
mantissa_from_magnitude(foamc_bits128 n, unsigned precision, unsigned *exponent,
                        foamc_rounding_mode rounding, unsigned negative)
{
        unsigned      length = 128 - foamc_clz(n, 128),
                      shift = length > precision ? length - precision : 0;
        foamc_bits128 top = shr128(n, shift);
        uint64_t      sig = top.lo;
        if (shift) {
                unsigned      halfway = testbit(n, shift - 1);
                foamc_bits128 rem =
                        foamc_bit_and(n, foamc_mask(shift - 1), 128);
                unsigned sticky = rem.lo != 0 || rem.hi != 0;
                if (round_increment(halfway, sticky, (unsigned) (sig & 1),
                                    negative, rounding))
                        ++sig;
        }
        /* Round-to-even might overflow the significand and increase exponent. */
        if (sig == (UINT64_C(1) << precision)) {
                ++length;
                sig >>= 1;
        }
        if (length <= precision && length)
                sig <<= precision - length;
        *exponent = length ? length - 1 : 0;
        return sig;
}
static foamc_status
int_to_ieee(foamc_bits128 x, unsigned width, foamc_signedness sg,
            unsigned precision, unsigned bias, foamc_rounding_mode rounding,
            foamc_conversion_policy policy, uint64_t *raw)
{
        unsigned negative = 0, exponent;
        uint64_t significand, mantissa, expbits;
        if (!raw)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(width))
                return FOAMC_BAD_WIDTH;
        if (sg > FOAMC_SIGNED || rounding > FOAMC_ROUND_DOWN ||
            policy > FOAMC_CONVERT_SATURATE)
                return FOAMC_BAD_ARGUMENT;
        x = foamc_normalize(x, width);
        if (sg == FOAMC_SIGNED && foamc_isnegative(x, width)) {
                negative = 1;
                x = foamc_negate(x, width);
        }
        if (foamc_equal(x, foamc_make(0, 0))) {
                *raw = 0;
                return FOAMC_OK;
        }
        significand = mantissa_from_magnitude(x, precision, &exponent, rounding,
                                              negative);
        expbits = exponent + bias;
        mantissa = significand & ((UINT64_C(1) << (precision - 1)) - 1);
        if (precision == 24) {
                if (expbits >= 255 && policy == FOAMC_CONVERT_SATURATE)
                        *raw = ((uint64_t) negative << 31) |
                               UINT32_C(0x7f7fffff);
                else
                        *raw = ((uint64_t) negative << 31) |
                               (expbits >= 255 ? UINT32_C(0x7f800000)
                                               : ((expbits << 23) | mantissa));
        }
        else
                *raw = ((uint64_t) negative << 63) | (expbits << 52) | mantissa;
        return FOAMC_OK;
}
foamc_status
foamc_int_to_float32(foamc_bits128 x, unsigned width, foamc_signedness sg,
                     float *out)
{
        uint64_t     bits;
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        s = int_to_ieee(x, width, sg, 24, 127, FOAMC_ROUND_NEAREST,
                        FOAMC_CONVERT_IEEE, &bits);
        if (s == FOAMC_OK)
                *out = foamc_bits32_bitcast_float((uint32_t) bits);
        return s;
}
foamc_status
foamc_int_to_float64(foamc_bits128 x, unsigned width, foamc_signedness sg,
                     double *out)
{
        uint64_t     bits;
        foamc_status s;
        if (!out)
                return FOAMC_BAD_ARGUMENT;
        s = int_to_ieee(x, width, sg, 53, 1023, FOAMC_ROUND_NEAREST,
                        FOAMC_CONVERT_IEEE, &bits);
        if (s == FOAMC_OK)
                *out = foamc_bits64_bitcast_float(bits);
        return s;
}

static unsigned
highbit_u64(uint64_t x)
{
        return x ? 63 - machine_clz64(x) : 0;
}
static unsigned
round_u64_right(uint64_t x, unsigned shift, unsigned negative,
                foamc_rounding_mode rounding, uint64_t *out)
{
        uint64_t q, rem = 0;
        unsigned halfway = 0, sticky = 0;
        if (shift == 0) {
                *out = x;
                return 0;
        }
        if (shift < 64) {
                q = x >> shift;
                rem = x & ((UINT64_C(1) << shift) - 1);
                halfway = (unsigned) ((rem >> (shift - 1)) & 1u);
                sticky = (rem & ((UINT64_C(1) << (shift - 1)) - 1)) != 0;
        }
        else if (shift == 64) {
                q = 0;
                rem = x;
                halfway = (unsigned) (x >> 63);
                sticky = (x & UINT64_C(0x7fffffffffffffff)) != 0;
        }
        else {
                q = 0;
                rem = x;
                sticky = x != 0;
        }
        if (round_increment(halfway, sticky, (unsigned) (q & 1), negative,
                            rounding))
                ++q;
        *out = q;
        return rem != 0;
}
static uint64_t
f32_max_finite(unsigned negative)
{
        return ((uint64_t) negative << 31) | UINT32_C(0x7f7fffff);
}
static uint64_t
f32_infinity(unsigned negative)
{
        return ((uint64_t) negative << 31) | UINT32_C(0x7f800000);
}
static uint64_t
float_overflow_f32(unsigned negative, foamc_rounding_mode rounding,
                   foamc_conversion_policy policy)
{
        unsigned to_inf = (rounding == FOAMC_ROUND_NEAREST) ||
                          (rounding == FOAMC_ROUND_UP && !negative) ||
                          (rounding == FOAMC_ROUND_DOWN && negative);
        if (policy == FOAMC_CONVERT_SATURATE || !to_inf)
                return f32_max_finite(negative);
        return f32_infinity(negative);
}
static foamc_status
f64_to_f32_bits(uint64_t raw, foamc_rounding_mode rounding,
                foamc_conversion_policy policy, uint64_t *out)
{
        unsigned sign = (unsigned) (raw >> 63),
                 ex = (unsigned) ((raw >> 52) & 0x7ffu), shift;
        uint64_t frac = raw & UINT64_C(0x000fffffffffffff), sig, q;
        int      e2, e;
        if (!out || rounding > FOAMC_ROUND_DOWN ||
            policy > FOAMC_CONVERT_SATURATE)
                return FOAMC_BAD_ARGUMENT;
        if (ex == 0x7ffu) {
                if (frac) {
                        /* Preserve NaN classification and sign; payload/signalling are unspecified. */
                        *out = ((uint64_t) sign << 31) | UINT32_C(0x7fc00000);
                }
                else if (policy == FOAMC_CONVERT_SATURATE)
                        *out = f32_max_finite(sign);
                else
                        *out = f32_infinity(sign);
                return FOAMC_OK;
        }
        if (ex == 0 && frac == 0) {
                *out = (uint64_t) sign << 31;
                return FOAMC_OK;
        }
        if (ex == 0) {
                sig = frac;
                e2 = -1074;
        }
        else {
                sig = frac | (UINT64_C(1) << 52);
                e2 = (int) ex - 1023 - 52;
        }
        e = (int) highbit_u64(sig) + e2;
        if (e > 127) {
                *out = float_overflow_f32(sign, rounding, policy);
                return FOAMC_OK;
        }
        if ((int) e >= -126) {
                unsigned lead = highbit_u64(sig);
                shift = lead > 23 ? lead - 23 : 0;
                if (lead < 23)
                        q = sig << (23 - lead);
                else
                        (void) round_u64_right(sig, shift, sign, rounding, &q);
                if (q == (UINT64_C(1) << 24)) {
                        q >>= 1;
                        ++e;
                }
                if (e > 127) {
                        *out = float_overflow_f32(sign, rounding, policy);
                        return FOAMC_OK;
                }
                *out = ((uint64_t) sign << 31) | ((uint64_t) (e + 127) << 23) |
                       (q & UINT32_C(0x7fffff));
                return FOAMC_OK;
        }
        /* Subnormal unit is 2^-149. This right shift may exceed 64. */
        shift = (unsigned) (-(e2 + 149));
        (void) round_u64_right(sig, shift, sign, rounding, &q);
        if (q >= (UINT64_C(1) << 23))
                *out = ((uint64_t) sign << 31) | UINT32_C(0x00800000);
        else
                *out = ((uint64_t) sign << 31) | q;
        return FOAMC_OK;
}
foamc_status
foamc_integer_to_float_bits(foamc_bits128 x, unsigned width,
                            foamc_signedness sign, unsigned float_width,
                            foamc_rounding_mode     rounding,
                            foamc_conversion_policy policy, uint64_t *out_bits)
{
        if (float_width == 32)
                return int_to_ieee(x, width, sign, 24, 127, rounding, policy,
                                   out_bits);
        if (float_width == 64)
                return int_to_ieee(x, width, sign, 53, 1023, rounding, policy,
                                   out_bits);
        return FOAMC_BAD_WIDTH;
}
foamc_status
foamc_integer_to_float128_bits(foamc_bits128 x, unsigned width,
                               foamc_signedness sign, foamc_bits128 *out_bits)
{
        unsigned      negative = 0, length, shift, halfway = 0, sticky = 0;
        foamc_bits128 q, rem;
        if (!out_bits)
                return FOAMC_BAD_ARGUMENT;
        if (!foamc_valid_width(width))
                return FOAMC_BAD_WIDTH;
        if (sign > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        x = foamc_normalize(x, width);
        if (sign == FOAMC_SIGNED && foamc_isnegative(x, width)) {
                negative = 1;
                x = foamc_negate(x, width);
        }
        if (foamc_equal(x, foamc_make(0, 0))) {
                *out_bits = foamc_make(0, 0);
                return FOAMC_OK;
        }
        length = 128 - foamc_clz(x, 128);
        shift = length > 113 ? length - 113 : 0;
        q = shr128(x, shift);
        if (shift) {
                halfway = testbit(x, shift - 1);
                rem = foamc_bit_and(x, foamc_mask(shift - 1), 128);
                sticky = rem.lo != 0 || rem.hi != 0;
                if (halfway && (sticky || (q.lo & 1u)))
                        q = addfull(q, foamc_make(1, 0));
        }
        if (q.hi & (UINT64_C(1) << 49)) {
                q = shr128(q, 1);
                ++length;
        }
        else if (length < 113)
                q = shl128(q, 113 - length);
        *out_bits = foamc_make(q.lo,
                               ((uint64_t) negative << 63) |
                                       ((uint64_t) (length - 1 + 16383) << 48) |
                                       (q.hi & UINT64_C(0x0000ffffffffffff)));
        return FOAMC_OK;
}
foamc_status
foamc_float_convert_bits(uint64_t input_bits, unsigned source_width,
                         unsigned                destination_width,
                         foamc_rounding_mode     rounding,
                         foamc_conversion_policy policy, uint64_t *out_bits)
{
        uint32_t b;
        unsigned sign, ex;
        uint64_t frac, sig;
        int      e2;
        unsigned lead, e;
        if (!out_bits || rounding > FOAMC_ROUND_DOWN ||
            policy > FOAMC_CONVERT_SATURATE)
                return FOAMC_BAD_ARGUMENT;
        if (source_width == destination_width) {
                *out_bits = input_bits;
                return FOAMC_OK;
        }
        /* Binary16 is the FOAM interchange carrier for Flo16.  Every finite
       binary16 value widens exactly to binary32; normalize the fields here
       instead of depending on a host _Float16 implementation. */
        if (source_width == 16 && destination_width == 32) {
                uint16_t h = (uint16_t) input_bits;
                unsigned hs = h >> 15, he = (h >> 10) & 31u;
                uint32_t hf = h & 1023u;
                uint32_t out = (uint32_t) hs << 31;
                if (he == 31u) {
                        out |= UINT32_C(0x7f800000);
                        if (hf)
                                out |= UINT32_C(0x00400000);
                }
                else if (he == 0) {
                        if (hf) {
                                unsigned lead = highbit_u64(hf);
                                int      exp = (int) lead - 24;
                                uint32_t sig = (uint32_t) hf << (23 - lead);
                                out |= (uint32_t) (exp + 127) << 23;
                                out |= sig & UINT32_C(0x7fffff);
                        }
                }
                else {
                        out |= (uint32_t) ((int) he - 15 + 127) << 23;
                        out |= hf << 13;
                }
                *out_bits = out;
                return FOAMC_OK;
        }
        if (source_width == 64 && destination_width == 32)
                return f64_to_f32_bits(input_bits, rounding, policy, out_bits);
        if (source_width != 32 || destination_width != 64)
                return FOAMC_BAD_WIDTH;
        b = (uint32_t) input_bits;
        sign = b >> 31;
        ex = (b >> 23) & 0xffu;
        frac = b & UINT32_C(0x7fffff);
        if (ex == 0xffu) {
                if (frac)
                        *out_bits = ((uint64_t) sign << 63) |
                                    UINT64_C(0x7ff8000000000000);
                else
                        *out_bits = ((uint64_t) sign << 63) |
                                    UINT64_C(0x7ff0000000000000);
                return FOAMC_OK;
        }
        if (ex == 0 && frac == 0) {
                *out_bits = (uint64_t) sign << 63;
                return FOAMC_OK;
        }
        if (ex == 0) {
                sig = frac;
                e2 = -149;
        }
        else {
                sig = frac | (UINT64_C(1) << 23);
                e2 = (int) ex - 127 - 23;
        }
        lead = highbit_u64(sig);
        e = (unsigned) ((int) lead + e2);
        if ((int) e >= -126) {
                uint64_t normalized = sig << (52 - lead);
                *out_bits = ((uint64_t) sign << 63) |
                            ((uint64_t) (e + 1023) << 52) |
                            (normalized & UINT64_C(0x000fffffffffffff));
        }
        else {
                /* Binary32 subnormals are all exactly representable in binary64. */
                unsigned de = (unsigned) (e + 1023);
                uint64_t normalized = sig << (52 - lead);
                *out_bits = ((uint64_t) sign << 63) | ((uint64_t) de << 52) |
                            (normalized & UINT64_C(0x000fffffffffffff));
        }
        return FOAMC_OK;
}

foamc_status
foamc_float128_to_float_bits(foamc_bits128 input, unsigned target_width,
                             uint64_t *output)
{
        if (!output)
                return FOAMC_BAD_ARGUMENT;
        return foamc_f128_to_ieee_bits(input, target_width, output)
                       ? FOAMC_OK
                       : FOAMC_BAD_WIDTH;
}
foamc_status
foamc_float_bits_to_float128(uint64_t input, unsigned source_width,
                             foamc_bits128 *output)
{
        if (!output)
                return FOAMC_BAD_ARGUMENT;
        return foamc_f128_from_ieee_bits(input, source_width, output)
                       ? FOAMC_OK
                       : FOAMC_BAD_WIDTH;
}

static foamc_bits128
shift_left_u64(uint64_t sig, unsigned shift)
{
        if (shift >= 128)
                return foamc_make(0, 0);
        if (shift >= 64)
                return foamc_make(0, sig << (shift - 64));
        return foamc_make(sig << shift, shift ? sig >> (64 - shift) : 0);
}
static foamc_bits128
power_of_two(unsigned bit)
{
        if (bit < 64)
                return foamc_make(UINT64_C(1) << bit, 0);
        return foamc_make(0, UINT64_C(1) << (bit - 64));
}
static unsigned
magnitude_in_range(foamc_bits128 magnitude, unsigned width,
                   foamc_signedness sign, unsigned negative)
{
        foamc_bits128 limit;
        if (sign == FOAMC_SIGNED) {
                if (negative)
                        limit = power_of_two(width - 1);
                else {
                        limit = width == 128
                                        ? foamc_make(
                                                  UINT64_MAX,
                                                  UINT64_C(0x7fffffffffffffff))
                                        : foamc_make(
                                                  (UINT64_C(1) << (width - 1)) -
                                                          1,
                                                  0);
                }
        }
        else {
                if (negative && !foamc_equal(magnitude, foamc_make(0, 0)))
                        return 0;
                limit = foamc_mask(width);
        }
        return foamc_compare(magnitude, limit, 128, FOAMC_UNSIGNED) <= 0;
}
foamc_status
foamc_float128_to_integer_bits(foamc_bits128 raw, unsigned integer_width,
                               foamc_signedness sign, foamc_bits128 *out_bits)
{
        unsigned      negative = (unsigned) (raw.hi >> 63),
                      exponent = (unsigned) ((raw.hi >> 48) & UINT64_C(0x7fff));
        foamc_bits128 significand =
                foamc_make(raw.lo, raw.hi & UINT64_C(0x0000ffffffffffff));
        foamc_bits128 magnitude = foamc_make(0, 0), result;
        int           e2;
        if (!out_bits || !foamc_valid_width(integer_width) ||
            sign > FOAMC_SIGNED)
                return FOAMC_BAD_ARGUMENT;
        if (exponent == 0x7fff)
                return FOAMC_CONVERSION_ERROR;
        if (exponent == 0 && significand.lo == 0 && significand.hi == 0) {
                *out_bits = foamc_make(0, 0);
                return FOAMC_OK;
        }
        if (exponent) {
                significand.hi |= UINT64_C(1) << 48;
                e2 = (int) exponent - 16383 - 112;
        }
        else
                e2 = 1 - 16383 - 112;
        if (e2 >= 0) {
                unsigned lead = 127 - foamc_clz(significand, 128);
                if ((unsigned) e2 + lead >= 128)
                        return FOAMC_CONVERSION_ERROR;
                magnitude = shl128(significand, (unsigned) e2);
        }
        else {
                unsigned shift = (unsigned) (-e2);
                magnitude = shift >= 128 ? foamc_make(0, 0)
                                         : shr128(significand, shift);
        }
        if (!magnitude_in_range(magnitude, integer_width, sign, negative))
                return FOAMC_CONVERSION_ERROR;
        result = negative && !foamc_equal(magnitude, foamc_make(0, 0))
                         ? foamc_negate(magnitude, integer_width)
                         : magnitude;
        *out_bits = foamc_normalize(result, integer_width);
        return FOAMC_OK;
}
foamc_status
foamc_float_to_integer_bits(uint64_t raw, unsigned float_width,
                            unsigned integer_width, foamc_signedness sign,
                            foamc_rounding_mode     rounding,
                            foamc_conversion_policy policy,
                            foamc_bits128          *out_bits)
{
        unsigned      eb, p, bias, ex, negative, lead, too_large = 0;
        uint64_t      frac, sig, q64 = 0;
        int           e2;
        foamc_bits128 mag = foamc_make(0, 0), result;
        if (!out_bits || (float_width != 32 && float_width != 64) ||
            !foamc_valid_width(integer_width) || sign > FOAMC_SIGNED ||
            rounding > FOAMC_ROUND_DOWN || policy > FOAMC_CONVERT_SATURATE)
                return FOAMC_BAD_ARGUMENT;
        eb = float_width == 32 ? 8 : 11;
        p = float_width == 32 ? 24 : 53;
        bias = float_width == 32 ? 127 : 1023;
        if (float_width == 32)
                raw = (uint32_t) raw;
        negative = (unsigned) (raw >> (float_width - 1));
        ex = (unsigned) ((raw >> (p - 1)) & ((UINT64_C(1) << eb) - 1));
        frac = raw & ((UINT64_C(1) << (p - 1)) - 1);
        if (ex == ((1u << eb) - 1)) {
                if (frac)
                        return FOAMC_CONVERSION_ERROR;
                if (policy != FOAMC_CONVERT_SATURATE)
                        return FOAMC_CONVERSION_ERROR;
                if (sign == FOAMC_UNSIGNED)
                        *out_bits = negative ? foamc_make(0, 0)
                                             : foamc_mask(integer_width);
                else if (negative)
                        *out_bits = power_of_two(integer_width - 1);
                else
                        *out_bits =
                                integer_width == 128
                                        ? foamc_make(
                                                  UINT64_MAX,
                                                  UINT64_C(0x7fffffffffffffff))
                                        : foamc_make((UINT64_C(1)
                                                      << (integer_width - 1)) -
                                                             1,
                                                     0);
                return FOAMC_OK;
        }
        if (ex == 0 && frac == 0) {
                *out_bits = foamc_make(0, 0);
                return FOAMC_OK;
        }
        if (ex == 0) {
                sig = frac;
                e2 = 1 - (int) bias - (int) (p - 1);
        }
        else {
                sig = frac | (UINT64_C(1) << (p - 1));
                e2 = (int) ex - (int) bias - (int) (p - 1);
        }
        lead = highbit_u64(sig);
        if (e2 >= 0) {
                if ((unsigned) e2 + lead >= 128)
                        too_large = 1;
                else
                        mag = shift_left_u64(sig, (unsigned) e2);
        }
        else {
                unsigned shift = (unsigned) (-e2);
                if (shift >= 64) {
                        q64 = 0;
                        if (rounding == FOAMC_ROUND_NEAREST &&
                            shift <= 64) { /* handled below for 64 */
                        }
                        if (shift <= 64)
                                (void) round_u64_right(sig, shift, negative,
                                                       rounding, &q64);
                        else if ((rounding == FOAMC_ROUND_UP && !negative) ||
                                 (rounding == FOAMC_ROUND_DOWN && negative))
                                q64 = 1;
                }
                else {
                        (void) round_u64_right(sig, shift, negative, rounding,
                                               &q64);
                }
                mag = foamc_make(q64, 0);
        }
        if (!too_large &&
            !magnitude_in_range(mag, integer_width, sign, negative))
                too_large = 1;
        if (too_large) {
                if (policy != FOAMC_CONVERT_SATURATE)
                        return FOAMC_CONVERSION_ERROR;
                if (sign == FOAMC_UNSIGNED)
                        *out_bits = negative ? foamc_make(0, 0)
                                             : foamc_mask(integer_width);
                else if (negative) {
                        if (integer_width == 128)
                                *out_bits = foamc_make(
                                        0, UINT64_C(0x8000000000000000));
                        else
                                *out_bits = foamc_make(
                                        UINT64_C(1) << (integer_width - 1), 0);
                }
                else
                        *out_bits =
                                integer_width == 128
                                        ? foamc_make(
                                                  UINT64_MAX,
                                                  UINT64_C(0x7fffffffffffffff))
                                        : foamc_make((UINT64_C(1)
                                                      << (integer_width - 1)) -
                                                             1,
                                                     0);
                return FOAMC_OK;
        }
        result = negative && !foamc_equal(mag, foamc_make(0, 0))
                         ? foamc_negate(mag, integer_width)
                         : mag;
        *out_bits = foamc_normalize(result, integer_width);
        return FOAMC_OK;
}

float
foamc_float32_muladd(float a, float b, float c)
{
        return foamc_f32_fma(a, b, c);
}
double
foamc_float64_muladd(double a, double b, double c)
{
        return foamc_f64_fma(a, b, c);
}
float
foamc_float32_next(float x)
{
        return foamc_f32_next(x);
}
float
foamc_float32_prev(float x)
{
        return foamc_f32_prev(x);
}
double
foamc_float64_next(double x)
{
        return foamc_f64_next(x);
}
double
foamc_float64_prev(double x)
{
        return foamc_f64_prev(x);
}
int
foamc_float32_compare(float a, float b, int *u)
{
        return foamc_f32_cmp(a, b, u);
}
int
foamc_float64_compare(double a, double b, int *u)
{
        return foamc_f64_cmp(a, b, u);
}
int
foamc_char_valid(uint32_t x)
{
        return foamc_char32_valid(x);
}
foamc_status
foamc_char_next(uint32_t x, uint32_t *out)
{
        return foamc_char32_next(x, out);
}
foamc_status
foamc_char_prev(uint32_t x, uint32_t *out)
{
        return foamc_char32_prev(x, out);
}

/* Execution boundary for defined-domain scalar operations. This is a diagnostic
 * rejection, not an Aldor exception/recovery convention. */
#include <stdio.h>
#include <stdlib.h>
const char *
foamc_status_message(foamc_status status)
{
        switch (status) {
        case FOAMC_DIVIDE_BY_ZERO:
                return "FOAM-DIVISION-BY-ZERO";
        case FOAMC_OVERFLOW:
                return "FOAM-DIVISION-OVERFLOW";
        case FOAMC_BAD_ARGUMENT:
                return "FOAM-INVALID-SCALAR-ARGUMENT";
        case FOAMC_BAD_WIDTH:
                return "FOAM-INVALID-SCALAR-WIDTH";
        case FOAMC_NOT_INVERTIBLE:
                return "FOAM-NOT-INVERTIBLE";
        case FOAMC_UNSUPPORTED:
                return "FOAM-UNSUPPORTED-SCALAR-OPERATION";
        case FOAMC_CONVERSION_ERROR:
                return "FOAM-CONVERSION-ERROR";
        case FOAMC_OK:
                return "FOAM-OK";
        }
        return "FOAM-UNKNOWN-SCALAR-STATUS";
}
void
foamc_require_status(foamc_status status)
{
        if (status != FOAMC_OK) {
                fprintf(stderr, "%s\n", foamc_status_message(status));
                exit(EXIT_FAILURE);
        }
}
