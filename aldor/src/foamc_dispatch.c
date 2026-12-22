/*****************************************************************************
 *
 * foamc_dispatch.c: Semantic primitive dispatch for the FOAM interpreter.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

#include "foamc_dispatch.h"
#include "foamc_int.h"
#include "foamc_bits.h"
#include "foamc_float.h"
#include "foamc_char.h"
#include "foamc_conv.h"
#include <limits.h>
#include <math.h>
#include <string.h>

static foamc_value
from_bits(foamc_bits128 b)
{
        foamc_value v;
        memset(&v, 0, sizeof(v));
        v.bits = b;
        return v;
}
static foamc_value
from_word(uint64_t x)
{
        return from_bits(foamc_make(x, 0));
}
static unsigned
arity(foamc_operation op)
{
        switch (op) {
        case FOAMC_OP_NOT:
        case FOAMC_OP_REVERSE1:
        case FOAMC_OP_REVERSE8:
        case FOAMC_OP_POPCOUNT:
        case FOAMC_OP_CLZ:
        case FOAMC_OP_CTZ:
        case FOAMC_OP_ZERO_EXTEND:
        case FOAMC_OP_SIGN_EXTEND:
        case FOAMC_OP_TRUNCATE:
        case FOAMC_OP_INT_TO_NAT_SAT:
        case FOAMC_OP_NAT_TO_INT_SAT:
        case FOAMC_OP_NEG:
        case FOAMC_OP_ABS:
        case FOAMC_OP_LENGTH:
        case FOAMC_OP_ISZERO:
        case FOAMC_OP_ISNEG:
        case FOAMC_OP_ISPOS:
        case FOAMC_OP_FSQRT:
        case FOAMC_OP_FNEXT:
        case FOAMC_OP_FPREV:
        case FOAMC_OP_FNEG:
        case FOAMC_OP_FABS:
        case FOAMC_OP_FISZERO:
        case FOAMC_OP_FISNEG:
        case FOAMC_OP_FISPOS:
        case FOAMC_OP_FISFINITE:
        case FOAMC_OP_FISINF:
        case FOAMC_OP_FISNAN:
        case FOAMC_OP_FSIGNBIT:
        case FOAMC_OP_CHAR_VALID:
        case FOAMC_OP_CHAR_NEXT:
        case FOAMC_OP_CHAR_PREV:
        case FOAMC_OP_EXTRACT:
                return 1;
        case FOAMC_OP_FMULADD:
        case FOAMC_OP_ADD_MOD:
        case FOAMC_OP_SUB_MOD:
        case FOAMC_OP_MUL_MOD:
        case FOAMC_OP_MULINV_MOD:
        case FOAMC_OP_POW_MOD:
        case FOAMC_OP_DIV_HILO:
        case FOAMC_OP_DIV_STEP:
        case FOAMC_OP_ADD_STEP:
        case FOAMC_OP_SUB_STEP:
        case FOAMC_OP_SHL_HILO:
        case FOAMC_OP_SHR_HILO:
        case FOAMC_OP_SAR_HILO:
                return 3;
        case FOAMC_OP_MUL_ADD_WIDE:
                return 4;
        default:
                return 2;
        }
}
static int
is_float(foamc_operation op)
{
        return op >= FOAMC_OP_FADD && op <= FOAMC_OP_FCOPYSIGN;
}
static int
is_char(foamc_operation op)
{
        return op >= FOAMC_OP_CHAR_VALID && op <= FOAMC_OP_CHAR_PREV;
}
/* Rotations are periodic; saturating a rotation count to width is wrong.
 * All supported widths divide 2^64, so high limbs vanish modulo width. */
static unsigned
rotate_argument(foamc_bits128 b, unsigned w)
{
        return (unsigned) (b.lo % w);
}
static unsigned
count_argument(foamc_bits128 b, unsigned w)
{
        if (b.hi || b.lo >= w)
                return w;
        return (unsigned) b.lo;
}
foamc_status
foamc_eval(const foamc_request *r, const foamc_value *a, unsigned n,
           foamc_result *o)
{
        foamc_bits128           x, y, z;
        foamc_arithmetic_result ar;
        foamc_div_result        dr;
        foamc_word_pair         wp;
        foamc_word_step_result  ws;
        foamc_word_div_result   wd;
        foamc_status            s = FOAMC_OK;
        unsigned                w;
        if (!r || !a || !o)
                return FOAMC_BAD_ARGUMENT;
        if (r->op < FOAMC_OP_NOT || r->op > FOAMC_OP_CHAR_PREV ||
            n != arity(r->op))
                return FOAMC_BAD_ARGUMENT;
        w = r->width;
        if (is_float(r->op)) {
                int predicate = 0;
                if (w != 32 && w != 64)
                        return FOAMC_UNSUPPORTED;
                if (r->mode != FOAMC_WRAP)
                        return FOAMC_UNSUPPORTED;
                memset(o, 0, sizeof(*o));
                o->count = 1;
                if (w == 32) {
                        float x = a[0].f32, y = n > 1 ? a[1].f32 : 0,
                              z = n > 2 ? a[2].f32 : 0;
                        int   unordered = 0;
                        switch (r->op) {
                        case FOAMC_OP_FADD:
                                o->values[0].f32 = foamc_f32_add(x, y);
                                break;
                        case FOAMC_OP_FSUB:
                                o->values[0].f32 = foamc_f32_sub(x, y);
                                break;
                        case FOAMC_OP_FMUL:
                                o->values[0].f32 = foamc_f32_mul(x, y);
                                break;
                        case FOAMC_OP_FDIV:
                                o->values[0].f32 = foamc_f32_div(x, y);
                                break;
                        case FOAMC_OP_FMULADD:
                                o->values[0].f32 = foamc_f32_fma(x, y, z);
                                break;
                        case FOAMC_OP_FSQRT:
                                o->values[0].f32 = foamc_f32_sqrt(x);
                                break;
                        case FOAMC_OP_FNEG:
                                o->values[0].f32 = foamc_f32_neg(x);
                                break;
                        case FOAMC_OP_FABS:
                                o->values[0].f32 = foamc_f32_abs(x);
                                break;
                        case FOAMC_OP_FNEXT:
                                o->values[0].f32 = foamc_f32_next(x);
                                break;
                        case FOAMC_OP_FPREV:
                                o->values[0].f32 = foamc_f32_prev(x);
                                break;
                        case FOAMC_OP_FCOPYSIGN:
                                o->values[0].f32 = foamc_f32_copy_sign(x, y);
                                break;
                        case FOAMC_OP_FCMP: {
                                int c = foamc_f32_cmp(x, y, &unordered);
                                o->values[0].f32 = unordered ? NAN : (float) c;
                                break;
                        }
                        case FOAMC_OP_FEQ:
                                predicate = x == y;
                                goto predicate_result;
                        case FOAMC_OP_FNE:
                                predicate = x != y;
                                goto predicate_result;
                        case FOAMC_OP_FLT:
                                predicate = x < y;
                                goto predicate_result;
                        case FOAMC_OP_FLE:
                                predicate = x <= y;
                                goto predicate_result;
                        case FOAMC_OP_FGT:
                                predicate = x > y;
                                goto predicate_result;
                        case FOAMC_OP_FGE:
                                predicate = x >= y;
                                goto predicate_result;
                        case FOAMC_OP_FISZERO:
                                predicate = foamc_f32_iszero(x);
                                goto predicate_result;
                        case FOAMC_OP_FISNEG:
                                predicate = foamc_f32_isneg(x);
                                goto predicate_result;
                        case FOAMC_OP_FISPOS:
                                predicate = foamc_f32_ispos(x);
                                goto predicate_result;
                        case FOAMC_OP_FISFINITE:
                                predicate = foamc_f32_isfinite(x);
                                goto predicate_result;
                        case FOAMC_OP_FISINF:
                                predicate = foamc_f32_isinf(x);
                                goto predicate_result;
                        case FOAMC_OP_FISNAN:
                                predicate = foamc_f32_isnan(x);
                                goto predicate_result;
                        case FOAMC_OP_FSIGNBIT:
                                predicate = foamc_f32_signbit(x);
                                goto predicate_result;
                        default:
                                return FOAMC_UNSUPPORTED;
                        }
                }
                else {
                        double x = a[0].f64, y = n > 1 ? a[1].f64 : 0,
                               z = n > 2 ? a[2].f64 : 0;
                        int    unordered = 0;
                        switch (r->op) {
                        case FOAMC_OP_FADD:
                                o->values[0].f64 = foamc_f64_add(x, y);
                                break;
                        case FOAMC_OP_FSUB:
                                o->values[0].f64 = foamc_f64_sub(x, y);
                                break;
                        case FOAMC_OP_FMUL:
                                o->values[0].f64 = foamc_f64_mul(x, y);
                                break;
                        case FOAMC_OP_FDIV:
                                o->values[0].f64 = foamc_f64_div(x, y);
                                break;
                        case FOAMC_OP_FMULADD:
                                o->values[0].f64 = foamc_f64_fma(x, y, z);
                                break;
                        case FOAMC_OP_FSQRT:
                                o->values[0].f64 = foamc_f64_sqrt(x);
                                break;
                        case FOAMC_OP_FNEG:
                                o->values[0].f64 = foamc_f64_neg(x);
                                break;
                        case FOAMC_OP_FABS:
                                o->values[0].f64 = foamc_f64_abs(x);
                                break;
                        case FOAMC_OP_FNEXT:
                                o->values[0].f64 = foamc_f64_next(x);
                                break;
                        case FOAMC_OP_FPREV:
                                o->values[0].f64 = foamc_f64_prev(x);
                                break;
                        case FOAMC_OP_FCOPYSIGN:
                                o->values[0].f64 = foamc_f64_copy_sign(x, y);
                                break;
                        case FOAMC_OP_FCMP: {
                                int c = foamc_f64_cmp(x, y, &unordered);
                                o->values[0].f64 = unordered ? NAN : (double) c;
                                break;
                        }
                        case FOAMC_OP_FEQ:
                                predicate = x == y;
                                goto predicate_result;
                        case FOAMC_OP_FNE:
                                predicate = x != y;
                                goto predicate_result;
                        case FOAMC_OP_FLT:
                                predicate = x < y;
                                goto predicate_result;
                        case FOAMC_OP_FLE:
                                predicate = x <= y;
                                goto predicate_result;
                        case FOAMC_OP_FGT:
                                predicate = x > y;
                                goto predicate_result;
                        case FOAMC_OP_FGE:
                                predicate = x >= y;
                                goto predicate_result;
                        case FOAMC_OP_FISZERO:
                                predicate = foamc_f64_iszero(x);
                                goto predicate_result;
                        case FOAMC_OP_FISNEG:
                                predicate = foamc_f64_isneg(x);
                                goto predicate_result;
                        case FOAMC_OP_FISPOS:
                                predicate = foamc_f64_ispos(x);
                                goto predicate_result;
                        case FOAMC_OP_FISFINITE:
                                predicate = foamc_f64_isfinite(x);
                                goto predicate_result;
                        case FOAMC_OP_FISINF:
                                predicate = foamc_f64_isinf(x);
                                goto predicate_result;
                        case FOAMC_OP_FISNAN:
                                predicate = foamc_f64_isnan(x);
                                goto predicate_result;
                        case FOAMC_OP_FSIGNBIT:
                                predicate = foamc_f64_signbit(x);
                                goto predicate_result;
                        default:
                                return FOAMC_UNSUPPORTED;
                        }
                }
                return FOAMC_OK;
        predicate_result:
                o->values[0] = from_word((uint64_t) predicate);
                return FOAMC_OK;
        }
        if (is_char(r->op)) {
                uint32_t v;
                if (w != 32 || a[0].bits.hi || a[0].bits.lo > UINT32_MAX)
                        return FOAMC_BAD_ARGUMENT;
                v = (uint32_t) a[0].bits.lo;
                if (r->op != FOAMC_OP_CHAR_VALID && !foamc_char32_valid(v))
                        return FOAMC_BAD_ARGUMENT;
                if (r->op >= FOAMC_OP_CHAR_CMP && r->op <= FOAMC_OP_CHAR_GE) {
                        uint32_t b;
                        int      c;
                        if (a[1].bits.hi || a[1].bits.lo > UINT32_MAX ||
                            !foamc_char32_valid((uint32_t) a[1].bits.lo))
                                return FOAMC_BAD_ARGUMENT;
                        b = (uint32_t) a[1].bits.lo;
                        c = (v > b) - (v < b);
                        switch (r->op) {
                        case FOAMC_OP_CHAR_CMP:
                                o->values[0] =
                                        from_word((uint64_t) (int64_t) c);
                                break;
                        case FOAMC_OP_CHAR_EQ:
                                o->values[0] = from_word(v == b);
                                break;
                        case FOAMC_OP_CHAR_NE:
                                o->values[0] = from_word(v != b);
                                break;
                        case FOAMC_OP_CHAR_LT:
                                o->values[0] = from_word(v < b);
                                break;
                        case FOAMC_OP_CHAR_LE:
                                o->values[0] = from_word(v <= b);
                                break;
                        case FOAMC_OP_CHAR_GT:
                                o->values[0] = from_word(v > b);
                                break;
                        case FOAMC_OP_CHAR_GE:
                                o->values[0] = from_word(v >= b);
                                break;
                        default:
                                return FOAMC_UNSUPPORTED;
                        }
                }
                else {
                        switch (r->op) {
                        case FOAMC_OP_CHAR_VALID:
                                o->values[0] = from_word(
                                        (uint64_t) foamc_char32_valid(v));
                                break;
                        case FOAMC_OP_CHAR_NEXT:
                                s = foamc_char32_next(v, &v);
                                if (s == FOAMC_OK)
                                        o->values[0] = from_word(v);
                                break;
                        case FOAMC_OP_CHAR_PREV:
                                s = foamc_char32_prev(v, &v);
                                if (s == FOAMC_OK)
                                        o->values[0] = from_word(v);
                                break;
                        default:
                                return FOAMC_UNSUPPORTED;
                        }
                }
                if (s == FOAMC_OK)
                        o->count = 1;
                return s;
        }
        if (!foamc_valid_width(w))
                return FOAMC_BAD_WIDTH;
        /* Storage-only carriers may participate in logic and conversions, but
     * not in executable integer or modular arithmetic. Width 128 remains a
     * computational width with out-of-line algorithms. */
        if (w < 32 &&
            ((r->op >= FOAMC_OP_ADD && r->op <= FOAMC_OP_ABS) ||
             (r->op >= FOAMC_OP_QUO && r->op <= FOAMC_OP_MOD) ||
             (r->op >= FOAMC_OP_ADD_MOD && r->op <= FOAMC_OP_POW_MOD)))
                return FOAMC_UNSUPPORTED;
        if (r->signedness > FOAMC_SIGNED || r->mode > FOAMC_CHECKED)
                return FOAMC_BAD_ARGUMENT;
        if (r->mode == FOAMC_CHECKED)
                return FOAMC_UNSUPPORTED;
        if (r->mode == FOAMC_SATURATE && r->op != FOAMC_OP_ADD &&
            r->op != FOAMC_OP_SUB && r->op != FOAMC_OP_MUL &&
            r->op != FOAMC_OP_NEG && r->op != FOAMC_OP_ABS)
                return FOAMC_UNSUPPORTED;
        x = foamc_normalize(a[0].bits, w);
        y = n > 1 ? foamc_normalize(a[1].bits, w) : foamc_make(0, 0);
        z = n > 2 ? foamc_normalize(a[2].bits, w) : foamc_make(0, 0);
        memset(o, 0, sizeof(*o));
        o->count = 1;
#define ONE(v)                                                                 \
        do {                                                                   \
                o->values[0] = from_bits(v);                                   \
                return FOAMC_OK;                                               \
        } while (0)
#define BITLOGIC(v) ONE(foamc_normalize((v), w))
/* Same header-only primitives as generated C; 128-bit logic operates on
 * two limbs. W is checked once above before any inline is reached. */
#define FAST1(NAME)                                                            \
        (w == 128 ? foamc_b128_##NAME(x)                                       \
                  : foamc_make(foamc_bword_##NAME(x.lo, w), 0))
#define FAST2(NAME)                                                            \
        (w == 128 ? foamc_b128_##NAME(x, y)                                    \
                  : foamc_make(foamc_bword_##NAME(x.lo, y.lo, w), 0))
#define FASTSH(NAME)                                                           \
        (w == 128 ? foamc_b128_##NAME(x, count_argument(a[1].bits, w))         \
                  : foamc_make(foamc_bword_##NAME(                             \
                                       x.lo, count_argument(a[1].bits, w), w), \
                               0))

        switch (r->op) {
        case FOAMC_OP_NOT:
                ONE(FAST1(not));
        case FOAMC_OP_AND:
                ONE(FAST2(and));
        case FOAMC_OP_OR:
                ONE(FAST2(or));
        case FOAMC_OP_XOR:
                ONE(FAST2(xor));
        case FOAMC_OP_ANDNOT:
                ONE(FAST2(andnot));
        case FOAMC_OP_ORNOT:
                ONE(FAST2(ornot));
        case FOAMC_OP_NAND:
                ONE(FAST2(nand));
        case FOAMC_OP_NOR:
                ONE(FAST2(nor));
        case FOAMC_OP_XNOR:
                ONE(FAST2(xnor));
        case FOAMC_OP_EQ:
                ONE(foamc_make(foamc_equal(x, y), 0));
        case FOAMC_OP_NE:
                ONE(foamc_make(!foamc_equal(x, y), 0));
        case FOAMC_OP_LT:
                ONE(foamc_make(foamc_compare(x, y, w, r->signedness) < 0, 0));
        case FOAMC_OP_LE:
                ONE(foamc_make(foamc_compare(x, y, w, r->signedness) <= 0, 0));
        case FOAMC_OP_GT:
                ONE(foamc_make(foamc_compare(x, y, w, r->signedness) > 0, 0));
        case FOAMC_OP_GE:
                ONE(foamc_make(foamc_compare(x, y, w, r->signedness) >= 0, 0));
        case FOAMC_OP_CMP:
                ONE(foamc_make((uint64_t) (int64_t) foamc_compare(
                                       x, y, w, r->signedness),
                               0));
        case FOAMC_OP_MIN:
                ONE(foamc_compare(x, y, w, r->signedness) <= 0 ? x : y);
        case FOAMC_OP_MAX:
                ONE(foamc_compare(x, y, w, r->signedness) >= 0 ? x : y);
        case FOAMC_OP_ISZERO:
                ONE(foamc_make(foamc_equal(x, foamc_make(0, 0)), 0));
        case FOAMC_OP_ISNEG:
                ONE(foamc_make(r->signedness == FOAMC_SIGNED &&
                                       foamc_compare(x, foamc_make(0, 0), w,
                                                     FOAMC_SIGNED) < 0,
                               0));
        case FOAMC_OP_ISPOS:
                ONE(foamc_make(foamc_compare(x, foamc_make(0, 0), w,
                                             r->signedness) > 0,
                               0));
        case FOAMC_OP_SHL:
                ONE(FASTSH(shl));
        case FOAMC_OP_SHR:
                ONE(FASTSH(shr));
        case FOAMC_OP_SAR:
                ONE(foamc_sar(x, count_argument(a[1].bits, w), w));
        case FOAMC_OP_ROTL:
                ONE(w == 128 ? foamc_b128_rotl(x, rotate_argument(a[1].bits, w))
                             : foamc_make(foamc_bword_rotl(
                                                  x.lo,
                                                  rotate_argument(a[1].bits, w),
                                                  w),
                                          0));
        case FOAMC_OP_ROTR:
                ONE(w == 128 ? foamc_b128_rotr(x, rotate_argument(a[1].bits, w))
                             : foamc_make(foamc_bword_rotr(
                                                  x.lo,
                                                  rotate_argument(a[1].bits, w),
                                                  w),
                                          0));
        case FOAMC_OP_REVERSE1:
                ONE(FAST1(reverse1));
        case FOAMC_OP_REVERSE8: {
                foamc_bits128 v;
                if (w < 8)
                        return FOAMC_BAD_WIDTH;
                v = w == 128 ? foamc_b128_reverse8(x)
                             : foamc_make(foamc_bword_reverse8(x.lo, w), 0);
                ONE(v);
                return s;
        }
        case FOAMC_OP_COMPRESS:
                ONE(foamc_compress(x, y, w));
        case FOAMC_OP_EXPAND:
                ONE(foamc_expand(x, y, w));
        case FOAMC_OP_EXTRACT: {
                foamc_bits128 v;
                s = foamc_extract(x, w, r->start, r->count, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_INSERT: {
                foamc_bits128 v;
                s = foamc_insert(x, y, w, r->start, r->count, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_CONCAT: {
                foamc_bits128 v;
                s = foamc_concat(x, y, w, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_POPCOUNT:
                ONE(foamc_make(w == 128 ? foamc_b128_popcount(x)
                                        : foamc_bword_popcount(x.lo),
                               0));
        case FOAMC_OP_CLZ:
                ONE(foamc_make(w == 128 ? foamc_b128_clz(x)
                                        : foamc_bword_clz(x.lo, w),
                               0));
        case FOAMC_OP_CTZ:
                ONE(foamc_make(w == 128 ? foamc_b128_ctz(x)
                                        : foamc_bword_ctz(x.lo, w),
                               0));
                /* Use exactly the same width-specific inlines in the interpreter and
     * generated C; only 128-bit arithmetic needs the generic core. */
#define INLINE_ARITH_BIN(OP)                                                   \
        do {                                                                   \
                if (w == 32) {                                                 \
                        foamc_i32_result u = foamc_i32_##OP(                   \
                                (uint32_t) x.lo, (uint32_t) y.lo,              \
                                r->signedness, r->mode);                       \
                        ar.value = foamc_make(u.value, 0);                     \
                        ar.overflow = u.overflow;                              \
                        s = FOAMC_OK;                                          \
                }                                                              \
                else if (w == 64) {                                            \
                        foamc_i64_result u = foamc_i64_##OP(                   \
                                x.lo, y.lo, r->signedness, r->mode);           \
                        ar.value = foamc_make(u.value, 0);                     \
                        ar.overflow = u.overflow;                              \
                        s = FOAMC_OK;                                          \
                }                                                              \
                else                                                           \
                        s = foamc_integer_##OP(x, y, w, r->signedness,         \
                                               r->mode, &ar);                  \
        } while (0)
#define INLINE_ARITH_UN(OP)                                                    \
        do {                                                                   \
                if (w == 32) {                                                 \
                        foamc_i32_result u = foamc_i32_##OP(                   \
                                (uint32_t) x.lo, r->signedness, r->mode);      \
                        ar.value = foamc_make(u.value, 0);                     \
                        ar.overflow = u.overflow;                              \
                        s = FOAMC_OK;                                          \
                }                                                              \
                else if (w == 64) {                                            \
                        foamc_i64_result u =                                   \
                                foamc_i64_##OP(x.lo, r->signedness, r->mode);  \
                        ar.value = foamc_make(u.value, 0);                     \
                        ar.overflow = u.overflow;                              \
                        s = FOAMC_OK;                                          \
                }                                                              \
                else                                                           \
                        s = foamc_integer_##OP(x, w, r->signedness, r->mode,   \
                                               &ar);                           \
        } while (0)
        case FOAMC_OP_ADD:
                INLINE_ARITH_BIN(add);
                break;
        case FOAMC_OP_SUB:
                INLINE_ARITH_BIN(sub);
                break;
        case FOAMC_OP_MUL:
                INLINE_ARITH_BIN(mul);
                break;
        case FOAMC_OP_NEG:
                INLINE_ARITH_UN(neg);
                break;
        case FOAMC_OP_ABS:
                INLINE_ARITH_UN(abs);
                break;
#undef INLINE_ARITH_BIN
#undef INLINE_ARITH_UN
        /* Gcd/Length are implemented as testable kernel helpers, but have no
     * approved FOAM signature/exception contract yet. */
        case FOAMC_OP_GCD:
        case FOAMC_OP_LENGTH:
                return FOAMC_UNSUPPORTED;
        case FOAMC_OP_QUO:
        case FOAMC_OP_REM:
        case FOAMC_OP_DIV:
                if (w == 32) {
                        foamc_i32_division u;
                        s = foamc_i32_div((uint32_t) x.lo, (uint32_t) y.lo,
                                          r->signedness, &u);
                        if (s == FOAMC_OK) {
                                dr.quotient = foamc_make(u.quotient, 0);
                                dr.remainder = foamc_make(u.remainder, 0);
                        }
                }
                else if (w == 64) {
                        foamc_i64_division u;
                        s = foamc_i64_div(x.lo, y.lo, r->signedness, &u);
                        if (s == FOAMC_OK) {
                                dr.quotient = foamc_make(u.quotient, 0);
                                dr.remainder = foamc_make(u.remainder, 0);
                        }
                }
                else
                        s = foamc_integer_div(x, y, w, r->signedness, &dr);
                if (s != FOAMC_OK)
                        return s;
                if (r->op == FOAMC_OP_QUO)
                        ONE(dr.quotient);
                if (r->op == FOAMC_OP_REM)
                        ONE(dr.remainder);
                o->values[0] = from_bits(dr.quotient);
                o->values[1] = from_bits(dr.remainder);
                o->count = 2;
                return FOAMC_OK;
        case FOAMC_OP_MOD: {
                foamc_bits128 v;
                if (w == 32) {
                        uint32_t u;
                        s = foamc_i32_mod((uint32_t) x.lo, (uint32_t) y.lo,
                                          r->signedness, &u);
                        v = foamc_make(s == FOAMC_OK ? u : 0, 0);
                }
                else if (w == 64) {
                        uint64_t u;
                        s = foamc_i64_mod(x.lo, y.lo, r->signedness, &u);
                        v = foamc_make(s == FOAMC_OK ? u : 0, 0);
                }
                else
                        s = foamc_integer_mod(x, y, w, r->signedness, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_ZERO_EXTEND:
                if (!foamc_valid_width(r->aux_width) || r->aux_width < w)
                        return FOAMC_BAD_WIDTH;
                ONE(foamc_zero_extend(x, w, r->aux_width));
        case FOAMC_OP_SIGN_EXTEND:
                if (!foamc_valid_width(r->aux_width) || r->aux_width < w)
                        return FOAMC_BAD_WIDTH;
                ONE(foamc_sign_extend(x, w, r->aux_width));
        case FOAMC_OP_TRUNCATE:
                if (!foamc_valid_width(r->aux_width) || r->aux_width > w)
                        return FOAMC_BAD_WIDTH;
                ONE(foamc_normalize(x, r->aux_width));
        case FOAMC_OP_INT_TO_NAT_SAT: {
                foamc_bits128 v;
                s = foamc_int_to_nat_sat(x, w, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_NAT_TO_INT_SAT: {
                foamc_bits128 v;
                s = foamc_nat_to_int_sat(x, w, &v);
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        case FOAMC_OP_ADD_MOD:
        case FOAMC_OP_SUB_MOD:
        case FOAMC_OP_MUL_MOD:
        case FOAMC_OP_MULINV_MOD:
        case FOAMC_OP_POW_MOD:
        case FOAMC_OP_INV_MOD:
        case FOAMC_OP_NEG_MOD: {
                foamc_bits128 v, modulus = (r->op == FOAMC_OP_INV_MOD ||
                                            r->op == FOAMC_OP_NEG_MOD)
                                                   ? y
                                                   : z;
                if (r->signedness != FOAMC_UNSIGNED)
                        return FOAMC_UNSUPPORTED;
                switch (r->op) {
                case FOAMC_OP_ADD_MOD:
                        s = foamc_bits_mod_add(x, y, modulus, w, &v);
                        break;
                case FOAMC_OP_SUB_MOD:
                        s = foamc_bits_mod_sub(x, y, modulus, w, &v);
                        break;
                case FOAMC_OP_MUL_MOD:
                        s = foamc_bits_mod_mul(x, y, modulus, w, &v);
                        break;
                case FOAMC_OP_MULINV_MOD:
                        s = foamc_bits_mod_div(x, y, modulus, w, &v);
                        break;
                case FOAMC_OP_POW_MOD:
                        s = foamc_bits_mod_pow(x, y, modulus, w, &v);
                        break;
                case FOAMC_OP_INV_MOD:
                        s = foamc_bits_mod_inv(x, modulus, w, &v);
                        break;
                case FOAMC_OP_NEG_MOD:
                        s = foamc_bits_mod_neg(x, modulus, w, &v);
                        break;
                default:
                        return FOAMC_UNSUPPORTED;
                }
                if (s == FOAMC_OK)
                        ONE(v);
                return s;
        }
        /* Count and carry/borrow conventions are not yet finalized. */
        case FOAMC_OP_ADD_STEP:
        case FOAMC_OP_SUB_STEP:
        case FOAMC_OP_SHL_HILO:
        case FOAMC_OP_SHR_HILO:
        case FOAMC_OP_SAR_HILO:
                return FOAMC_UNSUPPORTED;
        case FOAMC_OP_MUL_HILO:
                if (w != 64)
                        return FOAMC_UNSUPPORTED;
                wp = foamc_word_mul(x.lo, y.lo);
                o->count = 2;
                o->values[0] = from_word(wp.low);
                o->values[1] = from_word(wp.high);
                return FOAMC_OK;
        case FOAMC_OP_MUL_ADD_WIDE:
                if (w != 64)
                        return FOAMC_UNSUPPORTED;
                wp = foamc_word_muladd(x.lo, y.lo, z.lo, a[3].bits.lo);
                o->count = 2;
                o->values[0] = from_word(wp.low);
                o->values[1] = from_word(wp.high);
                return FOAMC_OK;
        case FOAMC_OP_DIV_HILO:
                if (w != 64)
                        return FOAMC_UNSUPPORTED;
                s = foamc_word_divhilo(x.lo, y.lo, z.lo, &wd);
                if (s == FOAMC_OK) {
                        o->count = 3;
                        o->values[0] = from_word(wd.low);
                        o->values[1] = from_word(wd.high);
                        o->values[2] = from_word(wd.remainder);
                }
                return s;
        case FOAMC_OP_DIV_STEP:
                if (w != 64)
                        return FOAMC_UNSUPPORTED;
                s = foamc_word_divstep(x.lo, y.lo, z.lo, &ws);
                if (s == FOAMC_OK) {
                        o->count = 2;
                        o->values[0] = from_word(ws.quotient);
                        o->values[1] = from_word(ws.remainder);
                }
                return s;
        default:
                return FOAMC_UNSUPPORTED;
        }
        if (s == FOAMC_OK)
                o->values[0] = from_bits(ar.value);
        return s;
#undef ONE
#undef BITLOGIC
#undef FAST1
#undef FAST2
#undef FASTSH
}
