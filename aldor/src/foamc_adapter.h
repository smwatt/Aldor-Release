/*****************************************************************************
 *
 * foamc_adapter.h: Typed C99 inlines over the existing Build 36.3 carrier
 * ABI.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Typed C99 inlines over the existing Build 36.3 carrier ABI.
 * Adapted from the user-supplied v4 shared-inlines package.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 */
#ifndef ALDOR_FOAMC_FOAM_C99_ADAPTER_H
#define ALDOR_FOAMC_FOAM_C99_ADAPTER_H
#include "foamc_chain.h"
#include "foamc_core.h"
#include "foamc_int.h"
#include "foamc_bits.h"
#include "foamc_float.h"
#include "foamc_boxflo.h"
#include "foamc_float16.h"
#include "foamc_float128.h"
#include "foamc_float128_arith.h"
#include "foamc_char.h"
#include "foamc_conv.h"
#include <float.h>
#include <math.h>
#ifdef __cplusplus
extern "C" {
#endif
extern void fiRaiseException(unsigned long);
#ifdef __cplusplus
}
#endif
static inline void
foamc_require_division_status(foamc_status status)
{
        if (status == FOAMC_OK)
                return;
        const char *reason = 0;
        if (status == FOAMC_DIVIDE_BY_ZERO)
                reason = "FOAM-DIVISION-BY-ZERO";
        else if (status == FOAMC_BAD_ARGUMENT)
                reason = "FOAM-CHAIN64-DIVSTEP-PRECONDITION";
        else if (status == FOAMC_OVERFLOW)
                reason = "FOAM-DIVISION-OVERFLOW";
        if (reason)
                fiRaiseException((unsigned long) reason);
        foamc_require_status(status);
}

static inline long
foamc_Flo32_Cmp(float a, float b)
{
        return (long) foamc_f32_cmp(a, b, 0);
}
static inline long
foamc_Flo64_Cmp(double a, double b)
{
        return (long) foamc_f64_cmp(a, b, 0);
}
static inline float
foamc_Flo32_Min(float a, float b)
{
        return foamc_f32_min(a, b);
}
static inline float
foamc_Flo32_Max(float a, float b)
{
        return foamc_f32_max(a, b);
}
static inline double
foamc_Flo64_Min(double a, double b)
{
        return foamc_f64_min(a, b);
}
static inline double
foamc_Flo64_Max(double a, double b)
{
        return foamc_f64_max(a, b);
}
static inline long
foamc_Flo32_Classify(float a)
{
        return (long) foamc_f32_classify_bits(foamc_f32_bits(a));
}
static inline long
foamc_Flo64_Classify(double a)
{
        return (long) foamc_f64_classify_bits(foamc_f64_bits(a));
}
static inline FiBits1
foamc_Flo32_IsFinite(float a)
{
        return (FiBits1) !!isfinite(a);
}
static inline FiBits1
foamc_Flo32_IsInf(float a)
{
        return (FiBits1) !!isinf(a);
}
static inline FiBits1
foamc_Flo32_IsNaN(float a)
{
        return (FiBits1) !!isnan(a);
}
static inline FiBits1
foamc_Flo32_SignBit(float a)
{
        return (FiBits1) !!signbit(a);
}
static inline FiBits1
foamc_Flo64_IsFinite(double a)
{
        return (FiBits1) !!isfinite(a);
}
static inline FiBits1
foamc_Flo64_IsInf(double a)
{
        return (FiBits1) !!isinf(a);
}
static inline FiBits1
foamc_Flo64_IsNaN(double a)
{
        return (FiBits1) !!isnan(a);
}
static inline FiBits1
foamc_Flo64_SignBit(double a)
{
        return (FiBits1) !!signbit(a);
}
#define FOAMC_F128_CONST(NAME, EXPR)                                           \
        static inline FiBits128 foamc_Flo128_##NAME(void)                      \
        {                                                                      \
                return EXPR();                                                 \
        }
FOAMC_F128_CONST(Zero, foamc_f128_zero)
FOAMC_F128_CONST(One, foamc_f128_one)
FOAMC_F128_CONST(NegZero, foamc_f128_neg_zero)
FOAMC_F128_CONST(NegOne, foamc_f128_neg_one)
FOAMC_F128_CONST(MinVal, foamc_f128_min_val)
FOAMC_F128_CONST(MaxVal, foamc_f128_max_val)
FOAMC_F128_CONST(Eps, foamc_f128_eps)
FOAMC_F128_CONST(MinNorm, foamc_f128_min_norm)
FOAMC_F128_CONST(MinSub, foamc_f128_min_sub)
FOAMC_F128_CONST(PosInf, foamc_f128_pos_inf)
FOAMC_F128_CONST(NegInf, foamc_f128_neg_inf)
FOAMC_F128_CONST(QNaN, foamc_f128_qnan)
#undef FOAMC_F128_CONST
static inline FiBits128
foamc_Flo128_Div(FiBits128 a, FiBits128 b)
{
        return foamc_f128_div(a, b);
}
static inline FiBits128
foamc_Flo128_Add(FiBits128 a, FiBits128 b)
{
        return foamc_f128_add(a, b);
}
static inline FiBits128
foamc_Flo128_Sqrt(FiBits128 a)
{
        return foamc_f128_sqrt(a);
}
static inline FiBits16
foamc_Flo16_Add(FiBits16 a, FiBits16 b)
{
        return foamc_f16_add(a, b);
}
static inline FiBits16
foamc_Flo16_Sub(FiBits16 a, FiBits16 b)
{
        return foamc_f16_sub(a, b);
}
static inline FiBits16
foamc_Flo16_Mul(FiBits16 a, FiBits16 b)
{
        return foamc_f16_mul(a, b);
}
static inline FiBits16
foamc_Flo16_Div(FiBits16 a, FiBits16 b)
{
        return foamc_f16_div(a, b);
}
static inline FiBits16
foamc_Flo16_Neg(FiBits16 a)
{
        return foamc_f16_neg(a);
}
static inline FiBits16
foamc_Flo16_Abs(FiBits16 a)
{
        return foamc_f16_abs(a);
}
static inline FiBits16
foamc_Flo16_Sqrt(FiBits16 a)
{
        return foamc_f16_sqrt(a);
}
static inline FiBits16
foamc_Flo16_Next(FiBits16 a)
{
        return foamc_f16_next(a);
}
static inline FiBits16
foamc_Flo16_Prev(FiBits16 a)
{
        return foamc_f16_prev(a);
}
static inline long
foamc_Flo16_Cmp(FiBits16 a, FiBits16 b)
{
        return (long) foamc_f16_cmp(a, b, (int *) 0);
}
static inline FiBits16
foamc_Flo16_Min(FiBits16 a, FiBits16 b)
{
        return foamc_f16_minmax(a, b, 0);
}
static inline FiBits16
foamc_Flo16_Max(FiBits16 a, FiBits16 b)
{
        return foamc_f16_minmax(a, b, 1);
}
static inline long
foamc_Flo16_Classify(FiBits16 a)
{
        return (long) foamc_f16_classify(a);
}
static inline FiBits1
foamc_Flo16_EQ(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (!foamc_f16_nan(a) && !foamc_f16_nan(b) &&
                          foamc_f16_cmp(a, b, (int *) 0) == 0);
}
static inline FiBits1
foamc_Flo16_NE(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (foamc_f16_nan(a) || foamc_f16_nan(b) ||
                          foamc_f16_cmp(a, b, (int *) 0) != 0);
}
static inline FiBits1
foamc_Flo16_LT(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (!foamc_f16_nan(a) && !foamc_f16_nan(b) &&
                          foamc_f16_cmp(a, b, (int *) 0) < 0);
}
static inline FiBits1
foamc_Flo16_LE(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (!foamc_f16_nan(a) && !foamc_f16_nan(b) &&
                          foamc_f16_cmp(a, b, (int *) 0) <= 0);
}
static inline FiBits1
foamc_Flo16_GT(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (!foamc_f16_nan(a) && !foamc_f16_nan(b) &&
                          foamc_f16_cmp(a, b, (int *) 0) > 0);
}
static inline FiBits1
foamc_Flo16_GE(FiBits16 a, FiBits16 b)
{
        return (FiBits1) (!foamc_f16_nan(a) && !foamc_f16_nan(b) &&
                          foamc_f16_cmp(a, b, (int *) 0) >= 0);
}
static inline FiBits1
foamc_Flo16_IsZero(FiBits16 a)
{
        return (FiBits1) foamc_f16_zero(a);
}
static inline FiBits1
foamc_Flo16_IsNeg(FiBits16 a)
{
        return (FiBits1) foamc_f16_is_negative(a);
}
static inline FiBits1
foamc_Flo16_IsPos(FiBits16 a)
{
        return (FiBits1) foamc_f16_is_positive(a);
}
static inline FiBits1
foamc_Flo16_IsFinite(FiBits16 a)
{
        return (FiBits1) foamc_f16_is_finite(a);
}
static inline FiBits1
foamc_Flo16_IsInf(FiBits16 a)
{
        return (FiBits1) foamc_f16_inf(a);
}
static inline FiBits1
foamc_Flo16_IsNaN(FiBits16 a)
{
        return (FiBits1) foamc_f16_nan(a);
}
static inline FiBits1
foamc_Flo16_SignBit(FiBits16 a)
{
        return (FiBits1) foamc_f16_signbit(a);
}
static inline FiBits16
foamc_Flo16_Zero(void)
{
        return foamc_f16_zero_value();
}
static inline FiBits16
foamc_Flo16_One(void)
{
        return foamc_f16_one();
}
static inline FiBits16
foamc_Flo16_NegZero(void)
{
        return foamc_f16_neg_zero();
}
static inline FiBits16
foamc_Flo16_NegOne(void)
{
        return foamc_f16_neg_one();
}
static inline FiBits16
foamc_Flo16_MinVal(void)
{
        return foamc_f16_min_val();
}
static inline FiBits16
foamc_Flo16_MaxVal(void)
{
        return foamc_f16_max_val();
}
static inline FiBits16
foamc_Flo16_Eps(void)
{
        return foamc_f16_eps();
}
static inline FiBits16
foamc_Flo16_MinNorm(void)
{
        return foamc_f16_min_norm();
}
static inline FiBits128
foamc_Flo128_Sub(FiBits128 a, FiBits128 b)
{
        return foamc_f128_sub(a, b);
}
static inline FiBits128
foamc_Flo128_Mul(FiBits128 a, FiBits128 b)
{
        return foamc_f128_mul(a, b);
}
static inline long
foamc_Flo128_Cmp(FiBits128 a, FiBits128 b)
{
        return (long) foamc_f128_cmp(a, b);
}
static inline FiBits128
foamc_Flo128_Min(FiBits128 a, FiBits128 b)
{
        return foamc_f128_minmax(a, b, 0);
}
static inline FiBits128
foamc_Flo128_Max(FiBits128 a, FiBits128 b)
{
        return foamc_f128_minmax(a, b, 1);
}
static inline long
foamc_Flo128_Classify(FiBits128 a)
{
        return (long) foamc_f128_class_code(a);
}
static inline FiBits1
foamc_Flo128_EQ(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_eq(a, b);
}
static inline FiBits1
foamc_Flo128_NE(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_ne(a, b);
}
static inline FiBits1
foamc_Flo128_LT(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_lt(a, b);
}
static inline FiBits1
foamc_Flo128_LE(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_le(a, b);
}
static inline FiBits1
foamc_Flo128_GT(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_gt(a, b);
}
static inline FiBits1
foamc_Flo128_GE(FiBits128 a, FiBits128 b)
{
        return (FiBits1) foamc_f128_ge(a, b);
}
static inline FiBits1
foamc_Flo128_IsZero(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_zero(a);
}
static inline FiBits1
foamc_Flo128_IsNeg(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_negative(a);
}
static inline FiBits1
foamc_Flo128_IsPos(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_positive(a);
}
static inline FiBits1
foamc_Flo128_IsFinite(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_finite(a);
}
static inline FiBits1
foamc_Flo128_IsInf(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_inf(a);
}
static inline FiBits1
foamc_Flo128_IsNaN(FiBits128 a)
{
        return (FiBits1) foamc_f128_is_nan(a);
}
static inline FiBits1
foamc_Flo128_SignBit(FiBits128 a)
{
        return (FiBits1) foamc_f128_sign(a);
}
static inline FiBits128
foamc_Flo128_Neg(FiBits128 a)
{
        return foamc_f128_neg(a);
}
static inline FiBits128
foamc_Flo128_Abs(FiBits128 a)
{
        return foamc_f128_abs(a);
}
static inline FiBits128
foamc_Flo128_Next(FiBits128 a)
{
        return foamc_f128_next(a);
}
static inline FiBits128
foamc_Flo128_Prev(FiBits128 a)
{
        return foamc_f128_prev(a);
}
/* Saturating machine arithmetic specializes signedness and width at compile time. */
#define FOAMC_SAT(K, W, T, S)                                                  \
        static inline T foamc_##K##W##_AddSat(T a, T b)                        \
        {                                                                      \
                return foamc_i##W##_add(a, b, S, FOAMC_SATURATE).value;        \
        }                                                                      \
        static inline T foamc_##K##W##_SubSat(T a, T b)                        \
        {                                                                      \
                return foamc_i##W##_sub(a, b, S, FOAMC_SATURATE).value;        \
        }                                                                      \
        static inline T foamc_##K##W##_MulSat(T a, T b)                        \
        {                                                                      \
                return foamc_i##W##_mul(a, b, S, FOAMC_SATURATE).value;        \
        }
FOAMC_SAT(Int, 16, FiBits16, FOAMC_SIGNED)
FOAMC_SAT(Nat, 16, FiBits16, FOAMC_UNSIGNED)
FOAMC_SAT(Int, 32, FiBits32, FOAMC_SIGNED)
FOAMC_SAT(Nat, 32, FiBits32, FOAMC_UNSIGNED)
FOAMC_SAT(Int, 64, FiBits64, FOAMC_SIGNED)
FOAMC_SAT(Nat, 64, FiBits64, FOAMC_UNSIGNED)
#undef FOAMC_SAT
/* Integer boundary values are carrier bit patterns; signed interpretation is
 * supplied by the operation/type descriptor, never by C signed overflow. */
#define FOAMC_INT_BOUNDS(W, T)                                                 \
        static inline T foamc_Int##W##_MinVal(void)                            \
        {                                                                      \
                return (T) (UINT64_C(1) << ((W) - 1));                         \
        }                                                                      \
        static inline T foamc_Int##W##_MaxVal(void)                            \
        {                                                                      \
                return (T) ((UINT64_C(1) << ((W) - 1)) - 1);                   \
        }                                                                      \
        static inline T foamc_Nat##W##_MinVal(void)                            \
        {                                                                      \
                return (T) 0;                                                  \
        }                                                                      \
        static inline T foamc_Nat##W##_MaxVal(void)                            \
        {                                                                      \
                return (T) ((UINT64_C(1) << (W)) - 1);                         \
        }
FOAMC_INT_BOUNDS(1, FiBits1)
FOAMC_INT_BOUNDS(2, FiBits2)
FOAMC_INT_BOUNDS(4, FiBits4)
FOAMC_INT_BOUNDS(8, FiBits8)
FOAMC_INT_BOUNDS(16, FiBits16)
FOAMC_INT_BOUNDS(32, FiBits32)
#undef FOAMC_INT_BOUNDS
static inline FiBits64
foamc_Int64_MinVal(void)
{
        return UINT64_C(0x8000000000000000);
}
static inline FiBits64
foamc_Int64_MaxVal(void)
{
        return UINT64_C(0x7fffffffffffffff);
}
static inline FiBits64
foamc_Nat64_MinVal(void)
{
        return UINT64_C(0);
}
static inline FiBits64
foamc_Nat64_MaxVal(void)
{
        return UINT64_MAX;
}
static inline FiBits128
foamc_Int128_MinVal(void)
{
        return foamc_make(0, UINT64_C(0x8000000000000000));
}
static inline FiBits128
foamc_Int128_MaxVal(void)
{
        return foamc_make(UINT64_MAX, UINT64_C(0x7fffffffffffffff));
}
static inline FiBits128
foamc_Nat128_MinVal(void)
{
        return foamc_make(0, 0);
}
static inline FiBits128
foamc_Nat128_MaxVal(void)
{
        return foamc_make(UINT64_MAX, UINT64_MAX);
}
#define FOAMC_MACHINE_CONSTANTS(K, W, T)                                       \
        static inline T foamc_##K##W##_Zero(void)                              \
        {                                                                      \
                return (T) 0;                                                  \
        }                                                                      \
        static inline T foamc_##K##W##_One(void)                               \
        {                                                                      \
                return (T) 1;                                                  \
        }
FOAMC_MACHINE_CONSTANTS(Int, 16, FiBits16)
FOAMC_MACHINE_CONSTANTS(Int, 32, FiBits32)
FOAMC_MACHINE_CONSTANTS(Nat, 16, FiBits16)
FOAMC_MACHINE_CONSTANTS(Nat, 32, FiBits32)
#undef FOAMC_MACHINE_CONSTANTS
static inline FiBits64
foamc_Int64_Zero(void)
{
        return 0;
}
static inline FiBits64
foamc_Int64_One(void)
{
        return 1;
}
static inline FiBits64
foamc_Nat64_Zero(void)
{
        return 0;
}
static inline FiBits64
foamc_Nat64_One(void)
{
        return 1;
}
static inline FiBits128
foamc_Int128_Zero(void)
{
        return foamc_make(0, 0);
}
static inline FiBits128
foamc_Int128_One(void)
{
        return foamc_make(1, 0);
}
static inline FiBits128
foamc_Nat128_Zero(void)
{
        return foamc_make(0, 0);
}
static inline FiBits128
foamc_Nat128_One(void)
{
        return foamc_make(1, 0);
}
#define FOAMC_BITS_CONSTANTS(W, T)                                             \
        static inline T foamc_Bits##W##_Zero(void)                             \
        {                                                                      \
                return (T) 0;                                                  \
        }                                                                      \
        static inline T foamc_Bits##W##_Ones(void)                             \
        {                                                                      \
                return (T) ((UINT64_C(1) << (W)) - 1);                         \
        }
FOAMC_BITS_CONSTANTS(1, FiBits1)
FOAMC_BITS_CONSTANTS(2, FiBits2)
FOAMC_BITS_CONSTANTS(4, FiBits4)
FOAMC_BITS_CONSTANTS(8, FiBits8)
FOAMC_BITS_CONSTANTS(16, FiBits16)
FOAMC_BITS_CONSTANTS(32, FiBits32)
#undef FOAMC_BITS_CONSTANTS
#define FOAMC_BITS_CARRY(W, T)                                                 \
        static inline void foamc_Bits##W##_AddCarry(FiBits1 c, T a, T b,       \
                                                    T *lo, FiBits1 *hi)        \
        {                                                                      \
                foamc_word_pair r = foamc_bword_addcarry(c, a, b, W);          \
                if (lo)                                                        \
                        *lo = (T) r.low;                                       \
                if (hi)                                                        \
                        *hi = (FiBits1) r.high;                                \
        }                                                                      \
        static inline void foamc_Bits##W##_SubBorrow(FiBits1 c, T a, T b,      \
                                                     T *lo, FiBits1 *hi)       \
        {                                                                      \
                foamc_word_pair r = foamc_bword_subborrow(c, a, b, W);         \
                if (lo)                                                        \
                        *lo = (T) r.low;                                       \
                if (hi)                                                        \
                        *hi = (FiBits1) r.high;                                \
        }
FOAMC_BITS_CARRY(1, FiBits1)
FOAMC_BITS_CARRY(2, FiBits2)
FOAMC_BITS_CARRY(4, FiBits4)
FOAMC_BITS_CARRY(8, FiBits8)
FOAMC_BITS_CARRY(16, FiBits16)
FOAMC_BITS_CARRY(32, FiBits32)
FOAMC_BITS_CARRY(64, FiBits64)
#undef FOAMC_BITS_CARRY
static inline void
foamc_Bits128_AddCarry(FiBits1 c, FiBits128 a, FiBits128 b, FiBits128 *lo,
                       FiBits1 *hi)
{
        FiBits1   carry;
        FiBits128 r = foamc_b128_addcarry(c, a, b, &carry);
        if (lo)
                *lo = r;
        if (hi)
                *hi = carry;
}
static inline void
foamc_Bits128_SubBorrow(FiBits1 c, FiBits128 a, FiBits128 b, FiBits128 *lo,
                        FiBits1 *hi)
{
        FiBits1   borrow;
        FiBits128 r = foamc_b128_subborrow(c, a, b, &borrow);
        if (lo)
                *lo = r;
        if (hi)
                *hi = borrow;
}
static inline FiBits64
foamc_Bits64_Zero(void)
{
        return UINT64_C(0);
}
static inline FiBits64
foamc_Bits64_Ones(void)
{
        return UINT64_MAX;
}
static inline FiBits128
foamc_Bits128_Zero(void)
{
        return foamc_make(0, 0);
}
static inline FiBits128
foamc_Bits128_Ones(void)
{
        return foamc_make(UINT64_MAX, UINT64_MAX);
}
static inline float
foamc_Flo32_MulAdd(float a, float b, float c)
{
        return foamc_f32_fma(a, b, c);
}
static inline double
foamc_Flo64_MulAdd(double a, double b, double c)
{
        return foamc_f64_fma(a, b, c);
}
/* Exact widening conversions; no external symbol or C ABI change. */
static inline FiBits2
foamc_Convert2_SignExtend1(FiBits1 a)
{
        return (FiBits2) foamc_b64_zext(foamc_b64_sext(a, 1), 2);
}
static inline FiBits2
foamc_Convert2_ZeroExtend1(FiBits1 a)
{
        return (FiBits2) foamc_b64_zext(a, 1);
}
static inline FiBits4
foamc_Convert4_SignExtend1(FiBits1 a)
{
        return (FiBits4) foamc_b64_zext(foamc_b64_sext(a, 1), 4);
}
static inline FiBits4
foamc_Convert4_ZeroExtend1(FiBits1 a)
{
        return (FiBits4) foamc_b64_zext(a, 1);
}
static inline FiBits4
foamc_Convert4_SignExtend2(FiBits2 a)
{
        return (FiBits4) foamc_b64_zext(foamc_b64_sext(a, 2), 4);
}
static inline FiBits4
foamc_Convert4_ZeroExtend2(FiBits2 a)
{
        return (FiBits4) foamc_b64_zext(a, 2);
}
static inline FiBits8
foamc_Convert8_SignExtend1(FiBits1 a)
{
        return (FiBits8) foamc_b64_zext(foamc_b64_sext(a, 1), 8);
}
static inline FiBits8
foamc_Convert8_ZeroExtend1(FiBits1 a)
{
        return (FiBits8) foamc_b64_zext(a, 1);
}
static inline FiBits8
foamc_Convert8_SignExtend2(FiBits2 a)
{
        return (FiBits8) foamc_b64_zext(foamc_b64_sext(a, 2), 8);
}
static inline FiBits8
foamc_Convert8_ZeroExtend2(FiBits2 a)
{
        return (FiBits8) foamc_b64_zext(a, 2);
}
static inline FiBits8
foamc_Convert8_SignExtend4(FiBits4 a)
{
        return (FiBits8) foamc_b64_zext(foamc_b64_sext(a, 4), 8);
}
static inline FiBits8
foamc_Convert8_ZeroExtend4(FiBits4 a)
{
        return (FiBits8) foamc_b64_zext(a, 4);
}
static inline FiBits16
foamc_Convert16_SignExtend1(FiBits1 a)
{
        return (FiBits16) foamc_b64_zext(foamc_b64_sext(a, 1), 16);
}
static inline FiBits16
foamc_Convert16_ZeroExtend1(FiBits1 a)
{
        return (FiBits16) foamc_b64_zext(a, 1);
}
static inline FiBits16
foamc_Convert16_SignExtend2(FiBits2 a)
{
        return (FiBits16) foamc_b64_zext(foamc_b64_sext(a, 2), 16);
}
static inline FiBits16
foamc_Convert16_ZeroExtend2(FiBits2 a)
{
        return (FiBits16) foamc_b64_zext(a, 2);
}
static inline FiBits16
foamc_Convert16_SignExtend4(FiBits4 a)
{
        return (FiBits16) foamc_b64_zext(foamc_b64_sext(a, 4), 16);
}
static inline FiBits16
foamc_Convert16_ZeroExtend4(FiBits4 a)
{
        return (FiBits16) foamc_b64_zext(a, 4);
}
static inline FiBits16
foamc_Convert16_SignExtend8(FiBits8 a)
{
        return (FiBits16) foamc_b64_zext(foamc_b64_sext(a, 8), 16);
}
static inline FiBits16
foamc_Convert16_ZeroExtend8(FiBits8 a)
{
        return (FiBits16) foamc_b64_zext(a, 8);
}
static inline FiBits32
foamc_Convert32_SignExtend1(FiBits1 a)
{
        return (FiBits32) foamc_b64_zext(foamc_b64_sext(a, 1), 32);
}
static inline FiBits32
foamc_Convert32_ZeroExtend1(FiBits1 a)
{
        return (FiBits32) foamc_b64_zext(a, 1);
}
static inline FiBits32
foamc_Convert32_SignExtend2(FiBits2 a)
{
        return (FiBits32) foamc_b64_zext(foamc_b64_sext(a, 2), 32);
}
static inline FiBits32
foamc_Convert32_ZeroExtend2(FiBits2 a)
{
        return (FiBits32) foamc_b64_zext(a, 2);
}
static inline FiBits32
foamc_Convert32_SignExtend4(FiBits4 a)
{
        return (FiBits32) foamc_b64_zext(foamc_b64_sext(a, 4), 32);
}
static inline FiBits32
foamc_Convert32_ZeroExtend4(FiBits4 a)
{
        return (FiBits32) foamc_b64_zext(a, 4);
}
static inline FiBits32
foamc_Convert32_SignExtend8(FiBits8 a)
{
        return (FiBits32) foamc_b64_zext(foamc_b64_sext(a, 8), 32);
}
static inline FiBits32
foamc_Convert32_ZeroExtend8(FiBits8 a)
{
        return (FiBits32) foamc_b64_zext(a, 8);
}
static inline FiBits32
foamc_Convert32_SignExtend16(FiBits16 a)
{
        return (FiBits32) foamc_b64_zext(foamc_b64_sext(a, 16), 32);
}
static inline FiBits32
foamc_Convert32_ZeroExtend16(FiBits16 a)
{
        return (FiBits32) foamc_b64_zext(a, 16);
}
static inline FiBits64
foamc_Convert64_SignExtend1(FiBits1 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 1), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend1(FiBits1 a)
{
        return (FiBits64) foamc_b64_zext(a, 1);
}
static inline FiBits64
foamc_Convert64_SignExtend2(FiBits2 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 2), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend2(FiBits2 a)
{
        return (FiBits64) foamc_b64_zext(a, 2);
}
static inline FiBits64
foamc_Convert64_SignExtend4(FiBits4 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 4), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend4(FiBits4 a)
{
        return (FiBits64) foamc_b64_zext(a, 4);
}
static inline FiBits64
foamc_Convert64_SignExtend8(FiBits8 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 8), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend8(FiBits8 a)
{
        return (FiBits64) foamc_b64_zext(a, 8);
}
static inline FiBits64
foamc_Convert64_SignExtend16(FiBits16 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 16), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend16(FiBits16 a)
{
        return (FiBits64) foamc_b64_zext(a, 16);
}
static inline FiBits64
foamc_Convert64_SignExtend32(FiBits32 a)
{
        return (FiBits64) foamc_b64_zext(foamc_b64_sext(a, 32), 64);
}
static inline FiBits64
foamc_Convert64_ZeroExtend32(FiBits32 a)
{
        return (FiBits64) foamc_b64_zext(a, 32);
}
static inline FiBits128
foamc_Convert128_SignExtend1(FiBits1 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 1, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend1(FiBits1 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 1, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend2(FiBits2 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 2, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend2(FiBits2 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 2, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend4(FiBits4 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 4, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend4(FiBits4 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 4, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend8(FiBits8 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 8, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend8(FiBits8 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 8, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend16(FiBits16 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 16, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend16(FiBits16 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 16, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend32(FiBits32 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 32, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend32(FiBits32 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 32, 128, 0);
}
static inline FiBits128
foamc_Convert128_SignExtend64(FiBits64 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 64, 128, 1);
}
static inline FiBits128
foamc_Convert128_ZeroExtend64(FiBits64 a)
{
        foamc_bits128 bits = {a, 0};
        return foamc_bits_extend(bits, 64, 128, 0);
}
/* Truncations and numeric widenings use only unsigned carrier arithmetic. */
#define FOAMC_TRUNC(S, D)                                                      \
        static inline FiBits##D foamc_Bits##S##_Trunc##D(FiBits##S a)          \
        {                                                                      \
                return (FiBits##D) foamc_b64_zext((uint64_t) a, D);            \
        }
FOAMC_TRUNC(2, 1)
FOAMC_TRUNC(4, 1) FOAMC_TRUNC(4, 2) FOAMC_TRUNC(8, 1) FOAMC_TRUNC(8, 2) FOAMC_TRUNC(8, 4) FOAMC_TRUNC(
        16,
        1) FOAMC_TRUNC(16,
                       2) FOAMC_TRUNC(16,
                                      4) FOAMC_TRUNC(16,
                                                     8) FOAMC_TRUNC(32,
                                                                    1) FOAMC_TRUNC(32,
                                                                                   2)
        FOAMC_TRUNC(32, 4) FOAMC_TRUNC(32, 8) FOAMC_TRUNC(32, 16) FOAMC_TRUNC(64, 1) FOAMC_TRUNC(
                64,
                2) FOAMC_TRUNC(64,
                               4) FOAMC_TRUNC(64,
                                              8) FOAMC_TRUNC(64,
                                                             16) FOAMC_TRUNC(64,
                                                                             32)
#undef FOAMC_TRUNC
#define FOAMC_TRUNC128(D)                                                      \
        static inline FiBits##D foamc_Bits128_Trunc##D(FiBits128 a)            \
        {                                                                      \
                return (FiBits##D) foamc_b64_zext(a.lo, D);                    \
        }
                FOAMC_TRUNC128(1) FOAMC_TRUNC128(2) FOAMC_TRUNC128(4) FOAMC_TRUNC128(
                        8) FOAMC_TRUNC128(16) FOAMC_TRUNC128(32) FOAMC_TRUNC128(64)
#undef FOAMC_TRUNC128
#define FOAMC_WIDEN(K, S, D, SIGNED)                                           \
        static inline FiBits##D foamc_##K##S##To##K##D(FiBits##S a)            \
        {                                                                      \
                return (FiBits##D)(                                            \
                        SIGNED ? foamc_b64_zext(foamc_b64_sext(a, S), D)       \
                               : foamc_b64_zext(a, S));                        \
        }
#define FOAMC_WIDEN128(K, S, SIGNED)                                           \
        static inline FiBits128 foamc_##K##S##To##K##128(FiBits##S a)          \
        {                                                                      \
                foamc_bits128 bits = {(uint64_t) a, 0};                        \
                return foamc_bits_extend(bits, S, 128, SIGNED);                \
        }
#define FOAMC_NATI(S, D)                                                       \
        static inline FiBits##D foamc_Nat##S##ToInt##D(FiBits##S a)            \
        {                                                                      \
                return (FiBits##D) foamc_b64_zext(a, S);                       \
        }
#define FOAMC_NATI128(S)                                                       \
        static inline FiBits128 foamc_Nat##S##ToInt128(FiBits##S a)            \
        {                                                                      \
                foamc_bits128 bits = {(uint64_t) a, 0};                        \
                return foamc_bits_extend(bits, S, 128, 0);                     \
        }
#define FOAMC_WIDEN_ONE(S, D)                                                  \
        FOAMC_WIDEN(Int, S, D, 1) FOAMC_WIDEN(Nat, S, D, 0) FOAMC_NATI(S, D)
#define FOAMC_WIDEN128_ONE(S)                                                  \
        FOAMC_WIDEN128(Int, S, 1) FOAMC_WIDEN128(Nat, S, 0) FOAMC_NATI128(S)
#define FOAMC_WIDEN_ROW7(S, D1, D2, D3, D4, D5, D6, D7)                        \
        FOAMC_WIDEN_ONE(S, D1)                                                 \
        FOAMC_WIDEN_ONE(S, D2) FOAMC_WIDEN_ONE(S, D3) FOAMC_WIDEN_ONE(S, D4)   \
                FOAMC_WIDEN_ONE(S, D5) FOAMC_WIDEN_ONE(S, D6)                  \
                        FOAMC_WIDEN_ONE(S, D7)
#define FOAMC_WIDEN_ROW6(S, D1, D2, D3, D4, D5, D6)                            \
        FOAMC_WIDEN_ONE(S, D1)                                                 \
        FOAMC_WIDEN_ONE(S, D2) FOAMC_WIDEN_ONE(S, D3) FOAMC_WIDEN_ONE(S, D4)   \
                FOAMC_WIDEN_ONE(S, D5) FOAMC_WIDEN_ONE(S, D6)
#define FOAMC_WIDEN_ROW5(S, D1, D2, D3, D4, D5)                                \
        FOAMC_WIDEN_ONE(S, D1)                                                 \
        FOAMC_WIDEN_ONE(S, D2) FOAMC_WIDEN_ONE(S, D3) FOAMC_WIDEN_ONE(S, D4)   \
                FOAMC_WIDEN_ONE(S, D5)
#define FOAMC_WIDEN_ROW4(S, D1, D2, D3, D4)                                    \
        FOAMC_WIDEN_ONE(S, D1)                                                 \
        FOAMC_WIDEN_ONE(S, D2) FOAMC_WIDEN_ONE(S, D3) FOAMC_WIDEN_ONE(S, D4)
#define FOAMC_WIDEN_ROW3(S, D1, D2, D3)                                        \
        FOAMC_WIDEN_ONE(S, D1) FOAMC_WIDEN_ONE(S, D2) FOAMC_WIDEN_ONE(S, D3)
#define FOAMC_WIDEN_ROW2(S, D1, D2)                                            \
        FOAMC_WIDEN_ONE(S, D1) FOAMC_WIDEN_ONE(S, D2)
#define FOAMC_WIDEN_ROW1(S, D1) FOAMC_WIDEN_ONE(S, D1)
                        FOAMC_WIDEN_ROW6(1, 2, 4, 8, 16, 32, 64) FOAMC_WIDEN128_ONE(1) FOAMC_WIDEN_ROW5(
                                2, 4, 8, 16, 32,
                                64) FOAMC_WIDEN128_ONE(2) FOAMC_WIDEN_ROW4(4, 8,
                                                                           16,
                                                                           32,
                                                                           64)
                                FOAMC_WIDEN128_ONE(4) FOAMC_WIDEN_ROW3(8, 16, 32, 64) FOAMC_WIDEN128_ONE(
                                        8) FOAMC_WIDEN_ROW2(16, 32,
                                                            64) FOAMC_WIDEN128_ONE(16)
                                        FOAMC_WIDEN_ROW1(32, 64) FOAMC_WIDEN128_ONE(
                                                32) FOAMC_WIDEN128_ONE(64)
#undef FOAMC_WIDEN_ROW6
#undef FOAMC_WIDEN_ROW5
#undef FOAMC_WIDEN_ROW4
#undef FOAMC_WIDEN_ROW3
#undef FOAMC_WIDEN_ROW2
#undef FOAMC_WIDEN_ROW1
#undef FOAMC_WIDEN_ONE
#undef FOAMC_WIDEN128_ONE
#undef FOAMC_WIDEN
#undef FOAMC_WIDEN128
#undef FOAMC_NATI
#undef FOAMC_NATI128
/* Fixed-width shifts/rotations use the existing inline bit implementation.
 * Going through the dynamic-width C ABI prevents the native compiler from
 * seeing that a constant word-boundary shift is just field selection. Keep
 * the full Bits64 count until the bounds/modulo operation: narrowing it first
 * would turn, for example, a shift by 2^32+1 into a shift by one. All operands
 * are still evaluated once. No public carrier or calling convention changes.
 */
#define FOAMC_BITS_SHIFT(W, T)                                                 \
        static inline T foamc_Bits##W##_ShL(T a, FiBits64 s)                   \
        {                                                                      \
                return s >= W ? (T) 0                                          \
                              : (T) foamc_bword_shl(a, (unsigned) s, W);       \
        }                                                                      \
        static inline T foamc_Bits##W##_ShR(T a, FiBits64 s)                   \
        {                                                                      \
                return s >= W ? (T) 0                                          \
                              : (T) foamc_bword_shr(a, (unsigned) s, W);       \
        }                                                                      \
        static inline T foamc_Bits##W##_RotL(T a, FiBits64 s)                  \
        {                                                                      \
                return (T) foamc_bword_rotl(a, (unsigned) (s % W), W);         \
        }                                                                      \
        static inline T foamc_Bits##W##_RotR(T a, FiBits64 s)                  \
        {                                                                      \
                return (T) foamc_bword_rotr(a, (unsigned) (s % W), W);         \
        }
                                                FOAMC_BITS_SHIFT(1, FiBits1) FOAMC_BITS_SHIFT(
                                                        2,
                                                        FiBits2) FOAMC_BITS_SHIFT(4,
                                                                                  FiBits4)
                                                        FOAMC_BITS_SHIFT(8, FiBits8) FOAMC_BITS_SHIFT(
                                                                16, FiBits16)
                                                                FOAMC_BITS_SHIFT(
                                                                        32,
                                                                        FiBits32)
                                                                        FOAMC_BITS_SHIFT(
                                                                                64,
                                                                                FiBits64)
#undef FOAMC_BITS_SHIFT
                                                                                static inline FiBits128
        foamc_Bits128_ShL(FiBits128 a, FiBits64 s)
{
        if (s >= 128) {
                FiBits128 z = {0, 0};
                return z;
        }
        return foamc_b128_shl(a, (unsigned) s);
}
static inline FiBits128
foamc_Bits128_ShR(FiBits128 a, FiBits64 s)
{
        if (s >= 128) {
                FiBits128 z = {0, 0};
                return z;
        }
        return foamc_b128_shr(a, (unsigned) s);
}
static inline FiBits128
foamc_Bits128_RotL(FiBits128 a, FiBits64 s)
{
        return foamc_b128_rotl(a, (unsigned) (s % 128));
}
static inline FiBits128
foamc_Bits128_RotR(FiBits128 a, FiBits64 s)
{
        return foamc_b128_rotr(a, (unsigned) (s % 128));
}
/* Chain64 adapters expose low-first argument/result conventions. */
static inline void
foamc_Chain64_AddStep(FiBits64 cin, FiBits64 a, FiBits64 b, FiBits64 *lo,
                      FiBits64 *cout)
{
        foamc_word_pair r = foamc_word_addstep_value(a, b, cin);
        if (lo)
                *lo = r.low;
        if (cout)
                *cout = r.high;
}
static inline void
foamc_Chain64_SubStep(FiBits64 bin, FiBits64 a, FiBits64 b, FiBits64 *lo,
                      FiBits64 *bout)
{
        foamc_word_pair r = foamc_word_substep_value(a, b, bin);
        if (lo)
                *lo = r.low;
        if (bout)
                *bout = r.high;
}
static inline void
foamc_Chain64_MulLoHI(FiBits64 a, FiBits64 b, FiBits64 *lo, FiBits64 *hi)
{
        foamc_word_pair r = foamc_word_mul_value(a, b);
        if (lo)
                *lo = r.low;
        if (hi)
                *hi = r.high;
}
static inline void
foamc_Chain64_MulAdd(FiBits64 cin, FiBits64 a, FiBits64 b, FiBits64 c,
                     FiBits64 *lo, FiBits64 *hi)
{
        foamc_word_pair r = foamc_word_muladd_value(a, b, c, cin);
        if (lo)
                *lo = r.low;
        if (hi)
                *hi = r.high;
}
static inline void
foamc_Chain64_MulSub(FiBits64 bin, FiBits64 a, FiBits64 b, FiBits64 c,
                     FiBits64 *lo, FiBits64 *bout)
{
        foamc_word_pair p = foamc_word_mul_value(b, c),
                        d = foamc_word_substep_value(a, p.low, bin);
        if (lo)
                *lo = d.low;
        if (bout)
                *bout = p.high + d.high;
}
static inline void
foamc_Chain64_DivStep(FiBits64 lo, FiBits64 hi, FiBits64 d, FiBits64 *q,
                      FiBits64 *r)
{
        foamc_word_step_result out;
        foamc_require_division_status(foamc_word_divstep(hi, lo, d, &out));
        if (q)
                *q = out.quotient;
        if (r)
                *r = out.remainder;
}
/* The mathematical DivStep contract is unchanged. Auxiliary state can be
 * ignored, and only GenC's independently validated facts permit reuse. The
 * facts are C-lowering parameters, not portable FOAM operands or assertions
 * supplied by Aldor. Invariant-divisor reuse and previous-remainder reuse are
 * separate: an independent numerator can reuse preparation without rn.
 *
 * With B=2^64, dn=d<<s and v=floor((B^2-1)/dn)-B. For hn<dn the estimate is
 * hn*v+concat(hn+1,ln), modulo B^2. The low estimate disambiguates its wrapped
 * high word; at most two exact corrections give q,rn. All arithmetic wraps
 * unsigned. Because dn and ln are multiples of2^s, rn is too. Thus a linked
 * next step consumes rn directly, and a raw r=rn>>s need only survive where
 * the mathematical result is actually observed. No managed allocation occurs.
 */
static inline FiBits64
foamc_div_normalized64(FiBits64 lo, FiBits64 hi, FiBits64 d, FiBits64 v,
                       FiBits64 *remainder)
{
        FiBits64 q, r;
#if FOAMC_NATIVE_CHAIN64 && FOAMC_NATIVE_REDUCTION_BRANCH
        FiBits64 pl, tmp;
        __asm__(FOAMC_CHAIN64_DIV_NORMALIZED
                : [q] "=&r"(q), [r] "=&r"(r), [pl] "=&r"(pl), [tmp] "=&r"(tmp)
                : [lo] "r"(lo), [hi] "r"(hi), [d] "r"(d), [v] "r"(v)
                : "cc");
#else
        foamc_word_pair p = foamc_word_mul_value(hi, v);
        FiBits64        pl = p.low + lo;
        q = p.high + hi + 1 + (pl < p.low);
        r = lo - q * d;
        if (r > pl) {
                --q;
                r += d;
        }
        if (r >= d) {
                ++q;
                r -= d;
        }
#endif
        *remainder = r;
        return q;
}
static inline void
foamc_divstep64_chain(FiBits64 lo, FiBits64 hi, FiBits64 d,
                      foamc_division_state64 input, FiChainHint hint,
                      unsigned facts, foamc_division_state64 *output,
                      FiBits64 *quotient, FiBits64 *remainder)
{
        foamc_division_state64 next;
        FiBits64               q, r, hn, ln;
        if (!(facts & FOAMC_AUX_DIVISOR)) {
                if (!d) {
                        foamc_require_division_status(FOAMC_DIVIDE_BY_ZERO);
                        return;
                }
                if (hi >= d) {
                        foamc_require_division_status(FOAMC_BAD_ARGUMENT);
                        return;
                }
                if (hint == FiChainNone) {
                        foamc_Chain64_DivStep(lo, hi, d, &q, &r);
                        if (quotient) {
                                *quotient = q;
                        }
                        if (remainder) {
                                *remainder = r;
                        }
                        if (output) {
                                *output = foamc_division_empty64();
                        }
                        return;
                }
                next.shift = foamc_bword_clz(d, 64);
                next.normalized = d << next.shift;
                {
                        foamc_word_step_result prepared;
                        foamc_require_division_status(foamc_word_divstep(
                                UINT64_MAX - next.normalized, UINT64_MAX,
                                next.normalized, &prepared));
                        next.inverse = prepared.quotient;
                }
        }
        else {
                next = input;
                if (!(facts & FOAMC_AUX_REMAINDER) && hi >= d) {
                        foamc_require_division_status(FOAMC_BAD_ARGUMENT);
                        return;
                }
        }
        /* Clang otherwise if-converts this normalization choice into five shifts,
     * comparisons and selections on EVERY normalized digit. Keep the no-shift
     * path separate; the other branch remains exact for every nonzero shift.
     * Matched actual-provider controls reduce normalized division from1.110 to
     * 1.010GMP without a material general-divisor regression. GCC already emits
     * the efficient branch, so leave its expression and portable targets alone.
     * This weighting is profitability information, never a divisor assumption.
     */
#if FOAMC_NATIVE_CHAIN64 && defined(CC_CLANG)
        if (__builtin_expect(!next.shift, 1))
#else
        if (!next.shift)
#endif
        {
                hn = (facts & FOAMC_AUX_REMAINDER) ? input.remainder : hi;
                ln = lo;
        }
        else {
                hn = ((facts & FOAMC_AUX_REMAINDER) ? input.remainder
                                                    : (hi << next.shift)) |
                     (lo >> (64 - next.shift));
                ln = lo << next.shift;
        }
        q = foamc_div_normalized64(ln, hn, next.normalized, next.inverse,
                                   &next.remainder);
        r = next.remainder >> next.shift;
        if (quotient) {
                *quotient = q;
        }
        if (remainder) {
                *remainder = r;
        }
        if (output) {
                *output = next;
        }
}
static inline void
foamc_Chain64_DivLoHI(FiBits64 lo, FiBits64 hi, FiBits64 d, FiBits64 *qlo,
                      FiBits64 *qhi, FiBits64 *r)
{
        foamc_word_div_result out;
        foamc_require_division_status(foamc_word_divhilo(hi, lo, d, &out));
        if (qlo)
                *qlo = out.low;
        if (qhi)
                *qhi = out.high;
        if (r)
                *r = out.remainder;
}
static inline void
foamc_Chain64_ShLLoHI(FiBits64 lo, FiBits64 hi, FiBits64 n, FiBits64 *lo2,
                      FiBits64 *hi2)
{
        foamc_word_pair r =
                foamc_word_shift(hi, lo, n > 128 ? 128 : (unsigned) n, 1, 0);
        if (lo2)
                *lo2 = r.low;
        if (hi2)
                *hi2 = r.high;
}
static inline void
foamc_Chain64_ShRLoHI(FiBits64 lo, FiBits64 hi, FiBits64 n, FiBits64 *lo2,
                      FiBits64 *hi2)
{
        foamc_word_pair r =
                foamc_word_shift(hi, lo, n > 128 ? 128 : (unsigned) n, 0, 0);
        if (lo2)
                *lo2 = r.low;
        if (hi2)
                *hi2 = r.high;
}
static inline void
foamc_Chain64_SarLoHI(FiBits64 lo, FiBits64 hi, FiBits64 n, FiBits64 *lo2,
                      FiBits64 *hi2)
{
        foamc_word_pair r =
                foamc_word_shift(hi, lo, n > 128 ? 128 : (unsigned) n, 0, 1);
        if (lo2)
                *lo2 = r.low;
        if (hi2)
                *hi2 = r.high;
}
static inline FiBits1
foamc_Bits1_Not(FiBits1 a)
{
        return foamc_b1_not(a);
}
static inline FiBits1
foamc_Bits1_And(FiBits1 a, FiBits1 b)
{
        return foamc_b1_and(a, b);
}
static inline FiBits1
foamc_Bits1_Or(FiBits1 a, FiBits1 b)
{
        return foamc_b1_or(a, b);
}
static inline FiBits1
foamc_Bits1_Xor(FiBits1 a, FiBits1 b)
{
        return foamc_b1_xor(a, b);
}
static inline FiBits1
foamc_Bits1_AndNot(FiBits1 a, FiBits1 b)
{
        return foamc_b1_andnot(a, b);
}
static inline FiBits1
foamc_Bits1_OrNot(FiBits1 a, FiBits1 b)
{
        return foamc_b1_ornot(a, b);
}
static inline FiBits1
foamc_Bits1_Nand(FiBits1 a, FiBits1 b)
{
        return foamc_b1_nand(a, b);
}
static inline FiBits1
foamc_Bits1_Nor(FiBits1 a, FiBits1 b)
{
        return foamc_b1_nor(a, b);
}
static inline FiBits1
foamc_Bits1_Xnor(FiBits1 a, FiBits1 b)
{
        return foamc_b1_xnor(a, b);
}
static inline FiBits1
foamc_Bits1_Reverse1(FiBits1 a)
{
        return foamc_b1_reverse1(a);
}
static inline FiBits1
foamc_Bits1_Compress(FiBits1 a, FiBits1 b)
{
        return (FiBits1) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0), 1))
                .lo;
}
static inline FiBits1
foamc_Bits1_Expand(FiBits1 a, FiBits1 b)
{
        return (FiBits1) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 1))
                .lo;
}
static inline FiBits1
foamc_Bits1_EQ(FiBits1 a, FiBits1 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits1_NE(FiBits1 a, FiBits1 b)
{
        return !(a == b);
}
static inline long
foamc_Int1_Cmp(FiBits1 a, FiBits1 b)
{
        return (long) (((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                        (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                       ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                        (FiBits1) (b ^ ((FiBits1) 1 << 0))));
}
static inline FiBits1
foamc_Int1_EQ(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c == 0;
}
static inline FiBits1
foamc_Int1_NE(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c != 0;
}
static inline FiBits1
foamc_Int1_LT(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c < 0;
}
static inline FiBits1
foamc_Int1_LE(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c <= 0;
}
static inline FiBits1
foamc_Int1_GT(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c > 0;
}
static inline FiBits1
foamc_Int1_GE(FiBits1 a, FiBits1 b)
{
        int c = ((FiBits1) (a ^ ((FiBits1) 1 << 0)) >
                 (FiBits1) (b ^ ((FiBits1) 1 << 0))) -
                ((FiBits1) (a ^ ((FiBits1) 1 << 0)) <
                 (FiBits1) (b ^ ((FiBits1) 1 << 0)));
        return c >= 0;
}
static inline FiBits1
foamc_Int1_IsZero(FiBits1 a)
{
        return foamc_Int1_EQ(a, 0);
}
static inline FiBits1
foamc_Int1_IsNeg(FiBits1 a)
{
        return foamc_Int1_LT(a, 0);
}
static inline FiBits1
foamc_Int1_IsPos(FiBits1 a)
{
        return foamc_Int1_GT(a, 0);
}
static inline long
foamc_Nat1_Cmp(FiBits1 a, FiBits1 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat1_EQ(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat1_NE(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat1_LT(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat1_LE(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat1_GT(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat1_GE(FiBits1 a, FiBits1 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat1_IsZero(FiBits1 a)
{
        return foamc_Nat1_EQ(a, 0);
}
static inline FiBits1
foamc_Convert1_IntToNatSat(FiBits1 a)
{
        return (a & ((FiBits1) 1 << 0)) ? 0 : a;
}
static inline FiBits1
foamc_Convert1_NatToIntSat(FiBits1 a)
{
        return (a & ((FiBits1) 1 << 0)) ? 0 : a;
}
static inline FiBits2
foamc_Bits2_Not(FiBits2 a)
{
        return foamc_b2_not(a);
}
static inline FiBits2
foamc_Bits2_And(FiBits2 a, FiBits2 b)
{
        return foamc_b2_and(a, b);
}
static inline FiBits2
foamc_Bits2_Or(FiBits2 a, FiBits2 b)
{
        return foamc_b2_or(a, b);
}
static inline FiBits2
foamc_Bits2_Xor(FiBits2 a, FiBits2 b)
{
        return foamc_b2_xor(a, b);
}
static inline FiBits2
foamc_Bits2_AndNot(FiBits2 a, FiBits2 b)
{
        return foamc_b2_andnot(a, b);
}
static inline FiBits2
foamc_Bits2_OrNot(FiBits2 a, FiBits2 b)
{
        return foamc_b2_ornot(a, b);
}
static inline FiBits2
foamc_Bits2_Nand(FiBits2 a, FiBits2 b)
{
        return foamc_b2_nand(a, b);
}
static inline FiBits2
foamc_Bits2_Nor(FiBits2 a, FiBits2 b)
{
        return foamc_b2_nor(a, b);
}
static inline FiBits2
foamc_Bits2_Xnor(FiBits2 a, FiBits2 b)
{
        return foamc_b2_xnor(a, b);
}
static inline FiBits2
foamc_Bits2_Reverse1(FiBits2 a)
{
        return foamc_b2_reverse1(a);
}
static inline FiBits2
foamc_Bits2_Compress(FiBits2 a, FiBits2 b)
{
        return (FiBits2) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0), 2))
                .lo;
}
static inline FiBits2
foamc_Bits2_Expand(FiBits2 a, FiBits2 b)
{
        return (FiBits2) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 2))
                .lo;
}
static inline FiBits1
foamc_Bits2_EQ(FiBits2 a, FiBits2 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits2_NE(FiBits2 a, FiBits2 b)
{
        return !(a == b);
}
static inline FiBits2
foamc_Bits2_Concat(FiBits1 a, FiBits1 b)
{
        return (FiBits2) (((FiBits2) a << 1) | b);
}
static inline long
foamc_Int2_Cmp(FiBits2 a, FiBits2 b)
{
        return (long) (((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                        (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                       ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                        (FiBits2) (b ^ ((FiBits2) 1 << 1))));
}
static inline FiBits1
foamc_Int2_EQ(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c == 0;
}
static inline FiBits1
foamc_Int2_NE(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c != 0;
}
static inline FiBits1
foamc_Int2_LT(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c < 0;
}
static inline FiBits1
foamc_Int2_LE(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c <= 0;
}
static inline FiBits1
foamc_Int2_GT(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c > 0;
}
static inline FiBits1
foamc_Int2_GE(FiBits2 a, FiBits2 b)
{
        int c = ((FiBits2) (a ^ ((FiBits2) 1 << 1)) >
                 (FiBits2) (b ^ ((FiBits2) 1 << 1))) -
                ((FiBits2) (a ^ ((FiBits2) 1 << 1)) <
                 (FiBits2) (b ^ ((FiBits2) 1 << 1)));
        return c >= 0;
}
static inline FiBits1
foamc_Int2_IsZero(FiBits2 a)
{
        return foamc_Int2_EQ(a, 0);
}
static inline FiBits1
foamc_Int2_IsNeg(FiBits2 a)
{
        return foamc_Int2_LT(a, 0);
}
static inline FiBits1
foamc_Int2_IsPos(FiBits2 a)
{
        return foamc_Int2_GT(a, 0);
}
static inline long
foamc_Nat2_Cmp(FiBits2 a, FiBits2 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat2_EQ(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat2_NE(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat2_LT(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat2_LE(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat2_GT(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat2_GE(FiBits2 a, FiBits2 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat2_IsZero(FiBits2 a)
{
        return foamc_Nat2_EQ(a, 0);
}
static inline FiBits2
foamc_Convert2_IntToNatSat(FiBits2 a)
{
        return (a & ((FiBits2) 1 << 1)) ? 0 : a;
}
static inline FiBits2
foamc_Convert2_NatToIntSat(FiBits2 a)
{
        return (a & ((FiBits2) 1 << 1)) ? 1 : a;
}
static inline FiBits4
foamc_Bits4_Not(FiBits4 a)
{
        return foamc_b4_not(a);
}
static inline FiBits4
foamc_Bits4_And(FiBits4 a, FiBits4 b)
{
        return foamc_b4_and(a, b);
}
static inline FiBits4
foamc_Bits4_Or(FiBits4 a, FiBits4 b)
{
        return foamc_b4_or(a, b);
}
static inline FiBits4
foamc_Bits4_Xor(FiBits4 a, FiBits4 b)
{
        return foamc_b4_xor(a, b);
}
static inline FiBits4
foamc_Bits4_AndNot(FiBits4 a, FiBits4 b)
{
        return foamc_b4_andnot(a, b);
}
static inline FiBits4
foamc_Bits4_OrNot(FiBits4 a, FiBits4 b)
{
        return foamc_b4_ornot(a, b);
}
static inline FiBits4
foamc_Bits4_Nand(FiBits4 a, FiBits4 b)
{
        return foamc_b4_nand(a, b);
}
static inline FiBits4
foamc_Bits4_Nor(FiBits4 a, FiBits4 b)
{
        return foamc_b4_nor(a, b);
}
static inline FiBits4
foamc_Bits4_Xnor(FiBits4 a, FiBits4 b)
{
        return foamc_b4_xnor(a, b);
}
static inline FiBits4
foamc_Bits4_Reverse1(FiBits4 a)
{
        return foamc_b4_reverse1(a);
}
static inline FiBits4
foamc_Bits4_Compress(FiBits4 a, FiBits4 b)
{
        return (FiBits4) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0), 4))
                .lo;
}
static inline FiBits4
foamc_Bits4_Expand(FiBits4 a, FiBits4 b)
{
        return (FiBits4) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 4))
                .lo;
}
static inline FiBits1
foamc_Bits4_EQ(FiBits4 a, FiBits4 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits4_NE(FiBits4 a, FiBits4 b)
{
        return !(a == b);
}
static inline FiBits4
foamc_Bits4_Concat(FiBits2 a, FiBits2 b)
{
        return (FiBits4) (((FiBits4) a << 2) | b);
}
static inline long
foamc_Int4_Cmp(FiBits4 a, FiBits4 b)
{
        return (long) (((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                        (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                       ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                        (FiBits4) (b ^ ((FiBits4) 1 << 3))));
}
static inline FiBits1
foamc_Int4_EQ(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c == 0;
}
static inline FiBits1
foamc_Int4_NE(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c != 0;
}
static inline FiBits1
foamc_Int4_LT(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c < 0;
}
static inline FiBits1
foamc_Int4_LE(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c <= 0;
}
static inline FiBits1
foamc_Int4_GT(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c > 0;
}
static inline FiBits1
foamc_Int4_GE(FiBits4 a, FiBits4 b)
{
        int c = ((FiBits4) (a ^ ((FiBits4) 1 << 3)) >
                 (FiBits4) (b ^ ((FiBits4) 1 << 3))) -
                ((FiBits4) (a ^ ((FiBits4) 1 << 3)) <
                 (FiBits4) (b ^ ((FiBits4) 1 << 3)));
        return c >= 0;
}
static inline FiBits1
foamc_Int4_IsZero(FiBits4 a)
{
        return foamc_Int4_EQ(a, 0);
}
static inline FiBits1
foamc_Int4_IsNeg(FiBits4 a)
{
        return foamc_Int4_LT(a, 0);
}
static inline FiBits1
foamc_Int4_IsPos(FiBits4 a)
{
        return foamc_Int4_GT(a, 0);
}
static inline long
foamc_Nat4_Cmp(FiBits4 a, FiBits4 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat4_EQ(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat4_NE(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat4_LT(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat4_LE(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat4_GT(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat4_GE(FiBits4 a, FiBits4 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat4_IsZero(FiBits4 a)
{
        return foamc_Nat4_EQ(a, 0);
}
static inline FiBits4
foamc_Convert4_IntToNatSat(FiBits4 a)
{
        return (a & ((FiBits4) 1 << 3)) ? 0 : a;
}
static inline FiBits4
foamc_Convert4_NatToIntSat(FiBits4 a)
{
        return (a & ((FiBits4) 1 << 3)) ? 7 : a;
}
static inline FiBits8
foamc_Bits8_Not(FiBits8 a)
{
        return foamc_b8_not(a);
}
static inline FiBits8
foamc_Bits8_And(FiBits8 a, FiBits8 b)
{
        return foamc_b8_and(a, b);
}
static inline FiBits8
foamc_Bits8_Or(FiBits8 a, FiBits8 b)
{
        return foamc_b8_or(a, b);
}
static inline FiBits8
foamc_Bits8_Xor(FiBits8 a, FiBits8 b)
{
        return foamc_b8_xor(a, b);
}
static inline FiBits8
foamc_Bits8_AndNot(FiBits8 a, FiBits8 b)
{
        return foamc_b8_andnot(a, b);
}
static inline FiBits8
foamc_Bits8_OrNot(FiBits8 a, FiBits8 b)
{
        return foamc_b8_ornot(a, b);
}
static inline FiBits8
foamc_Bits8_Nand(FiBits8 a, FiBits8 b)
{
        return foamc_b8_nand(a, b);
}
static inline FiBits8
foamc_Bits8_Nor(FiBits8 a, FiBits8 b)
{
        return foamc_b8_nor(a, b);
}
static inline FiBits8
foamc_Bits8_Xnor(FiBits8 a, FiBits8 b)
{
        return foamc_b8_xnor(a, b);
}
static inline FiBits8
foamc_Bits8_Reverse1(FiBits8 a)
{
        return foamc_b8_reverse1(a);
}
static inline FiBits8
foamc_Bits8_Reverse8(FiBits8 a)
{
        return foamc_b8_reverse8(a);
}
static inline FiBits8
foamc_Bits8_Compress(FiBits8 a, FiBits8 b)
{
        return (FiBits8) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0), 8))
                .lo;
}
static inline FiBits8
foamc_Bits8_Expand(FiBits8 a, FiBits8 b)
{
        return (FiBits8) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 8))
                .lo;
}
static inline FiBits1
foamc_Bits8_EQ(FiBits8 a, FiBits8 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits8_NE(FiBits8 a, FiBits8 b)
{
        return !(a == b);
}
static inline FiBits8
foamc_Bits8_Concat(FiBits4 a, FiBits4 b)
{
        return (FiBits8) (((FiBits8) a << 4) | b);
}
static inline long
foamc_Int8_Cmp(FiBits8 a, FiBits8 b)
{
        return (long) (((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                        (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                       ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                        (FiBits8) (b ^ ((FiBits8) 1 << 7))));
}
static inline FiBits1
foamc_Int8_EQ(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c == 0;
}
static inline FiBits1
foamc_Int8_NE(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c != 0;
}
static inline FiBits1
foamc_Int8_LT(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c < 0;
}
static inline FiBits1
foamc_Int8_LE(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c <= 0;
}
static inline FiBits1
foamc_Int8_GT(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c > 0;
}
static inline FiBits1
foamc_Int8_GE(FiBits8 a, FiBits8 b)
{
        int c = ((FiBits8) (a ^ ((FiBits8) 1 << 7)) >
                 (FiBits8) (b ^ ((FiBits8) 1 << 7))) -
                ((FiBits8) (a ^ ((FiBits8) 1 << 7)) <
                 (FiBits8) (b ^ ((FiBits8) 1 << 7)));
        return c >= 0;
}
static inline FiBits1
foamc_Int8_IsZero(FiBits8 a)
{
        return foamc_Int8_EQ(a, 0);
}
static inline FiBits1
foamc_Int8_IsNeg(FiBits8 a)
{
        return foamc_Int8_LT(a, 0);
}
static inline FiBits1
foamc_Int8_IsPos(FiBits8 a)
{
        return foamc_Int8_GT(a, 0);
}
static inline long
foamc_Nat8_Cmp(FiBits8 a, FiBits8 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat8_EQ(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat8_NE(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat8_LT(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat8_LE(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat8_GT(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat8_GE(FiBits8 a, FiBits8 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat8_IsZero(FiBits8 a)
{
        return foamc_Nat8_EQ(a, 0);
}
static inline FiBits8
foamc_Convert8_IntToNatSat(FiBits8 a)
{
        return (a & ((FiBits8) 1 << 7)) ? 0 : a;
}
static inline FiBits8
foamc_Convert8_NatToIntSat(FiBits8 a)
{
        return (a & ((FiBits8) 1 << 7)) ? 127 : a;
}
static inline FiBits16
foamc_Bits16_Not(FiBits16 a)
{
        return foamc_b16_not(a);
}
static inline FiBits16
foamc_Bits16_And(FiBits16 a, FiBits16 b)
{
        return foamc_b16_and(a, b);
}
static inline FiBits16
foamc_Bits16_Or(FiBits16 a, FiBits16 b)
{
        return foamc_b16_or(a, b);
}
static inline FiBits16
foamc_Bits16_Xor(FiBits16 a, FiBits16 b)
{
        return foamc_b16_xor(a, b);
}
static inline FiBits16
foamc_Bits16_AndNot(FiBits16 a, FiBits16 b)
{
        return foamc_b16_andnot(a, b);
}
static inline FiBits16
foamc_Bits16_OrNot(FiBits16 a, FiBits16 b)
{
        return foamc_b16_ornot(a, b);
}
static inline FiBits16
foamc_Bits16_Nand(FiBits16 a, FiBits16 b)
{
        return foamc_b16_nand(a, b);
}
static inline FiBits16
foamc_Bits16_Nor(FiBits16 a, FiBits16 b)
{
        return foamc_b16_nor(a, b);
}
static inline FiBits16
foamc_Bits16_Xnor(FiBits16 a, FiBits16 b)
{
        return foamc_b16_xnor(a, b);
}
static inline FiBits16
foamc_Bits16_Reverse1(FiBits16 a)
{
        return foamc_b16_reverse1(a);
}
static inline FiBits16
foamc_Bits16_Reverse8(FiBits16 a)
{
        return foamc_b16_reverse8(a);
}
static inline FiBits16
foamc_Bits16_Compress(FiBits16 a, FiBits16 b)
{
        return (FiBits16) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0),
                                          16))
                .lo;
}
static inline FiBits16
foamc_Bits16_Expand(FiBits16 a, FiBits16 b)
{
        return (FiBits16) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 16))
                .lo;
}
static inline FiBits1
foamc_Bits16_EQ(FiBits16 a, FiBits16 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits16_NE(FiBits16 a, FiBits16 b)
{
        return !(a == b);
}
static inline FiBits16
foamc_Bits16_Concat(FiBits8 a, FiBits8 b)
{
        return (FiBits16) (((FiBits16) a << 8) | b);
}
static inline long
foamc_Int16_Cmp(FiBits16 a, FiBits16 b)
{
        return (long) (((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                        (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                       ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                        (FiBits16) (b ^ ((FiBits16) 1 << 15))));
}
static inline FiBits1
foamc_Int16_EQ(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c == 0;
}
static inline FiBits1
foamc_Int16_NE(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c != 0;
}
static inline FiBits1
foamc_Int16_LT(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c < 0;
}
static inline FiBits1
foamc_Int16_LE(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c <= 0;
}
static inline FiBits1
foamc_Int16_GT(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c > 0;
}
static inline FiBits1
foamc_Int16_GE(FiBits16 a, FiBits16 b)
{
        int c = ((FiBits16) (a ^ ((FiBits16) 1 << 15)) >
                 (FiBits16) (b ^ ((FiBits16) 1 << 15))) -
                ((FiBits16) (a ^ ((FiBits16) 1 << 15)) <
                 (FiBits16) (b ^ ((FiBits16) 1 << 15)));
        return c >= 0;
}
static inline FiBits1
foamc_Int16_IsZero(FiBits16 a)
{
        return foamc_Int16_EQ(a, 0);
}
static inline FiBits1
foamc_Int16_IsNeg(FiBits16 a)
{
        return foamc_Int16_LT(a, 0);
}
static inline FiBits1
foamc_Int16_IsPos(FiBits16 a)
{
        return foamc_Int16_GT(a, 0);
}
static inline long
foamc_Nat16_Cmp(FiBits16 a, FiBits16 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat16_EQ(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat16_NE(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat16_LT(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat16_LE(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat16_GT(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat16_GE(FiBits16 a, FiBits16 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat16_IsZero(FiBits16 a)
{
        return foamc_Nat16_EQ(a, 0);
}
static inline FiBits16
foamc_Convert16_IntToNatSat(FiBits16 a)
{
        return (a & ((FiBits16) 1 << 15)) ? 0 : a;
}
static inline FiBits16
foamc_Convert16_NatToIntSat(FiBits16 a)
{
        return (a & ((FiBits16) 1 << 15)) ? 32767 : a;
}
static inline FiBits32
foamc_Bits32_Not(FiBits32 a)
{
        return foamc_b32_not(a);
}
static inline FiBits32
foamc_Bits32_And(FiBits32 a, FiBits32 b)
{
        return foamc_b32_and(a, b);
}
static inline FiBits32
foamc_Bits32_Or(FiBits32 a, FiBits32 b)
{
        return foamc_b32_or(a, b);
}
static inline FiBits32
foamc_Bits32_Xor(FiBits32 a, FiBits32 b)
{
        return foamc_b32_xor(a, b);
}
static inline FiBits32
foamc_Bits32_AndNot(FiBits32 a, FiBits32 b)
{
        return foamc_b32_andnot(a, b);
}
static inline FiBits32
foamc_Bits32_OrNot(FiBits32 a, FiBits32 b)
{
        return foamc_b32_ornot(a, b);
}
static inline FiBits32
foamc_Bits32_Nand(FiBits32 a, FiBits32 b)
{
        return foamc_b32_nand(a, b);
}
static inline FiBits32
foamc_Bits32_Nor(FiBits32 a, FiBits32 b)
{
        return foamc_b32_nor(a, b);
}
static inline FiBits32
foamc_Bits32_Xnor(FiBits32 a, FiBits32 b)
{
        return foamc_b32_xnor(a, b);
}
static inline FiBits32
foamc_Bits32_Reverse1(FiBits32 a)
{
        return foamc_b32_reverse1(a);
}
static inline FiBits32
foamc_Bits32_Reverse8(FiBits32 a)
{
        return foamc_b32_reverse8(a);
}
static inline FiBits32
foamc_Bits32_Compress(FiBits32 a, FiBits32 b)
{
        return (FiBits32) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0),
                                          32))
                .lo;
}
static inline FiBits32
foamc_Bits32_Expand(FiBits32 a, FiBits32 b)
{
        return (FiBits32) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 32))
                .lo;
}
static inline FiBits1
foamc_Bits32_EQ(FiBits32 a, FiBits32 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits32_NE(FiBits32 a, FiBits32 b)
{
        return !(a == b);
}
static inline FiBits32
foamc_Bits32_Concat(FiBits16 a, FiBits16 b)
{
        return (FiBits32) (((FiBits32) a << 16) | b);
}
static inline long
foamc_Int32_Cmp(FiBits32 a, FiBits32 b)
{
        return (long) (((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                        (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                       ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                        (FiBits32) (b ^ ((FiBits32) 1 << 31))));
}
static inline FiBits1
foamc_Int32_EQ(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c == 0;
}
static inline FiBits1
foamc_Int32_NE(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c != 0;
}
static inline FiBits1
foamc_Int32_LT(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c < 0;
}
static inline FiBits1
foamc_Int32_LE(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c <= 0;
}
static inline FiBits1
foamc_Int32_GT(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c > 0;
}
static inline FiBits1
foamc_Int32_GE(FiBits32 a, FiBits32 b)
{
        int c = ((FiBits32) (a ^ ((FiBits32) 1 << 31)) >
                 (FiBits32) (b ^ ((FiBits32) 1 << 31))) -
                ((FiBits32) (a ^ ((FiBits32) 1 << 31)) <
                 (FiBits32) (b ^ ((FiBits32) 1 << 31)));
        return c >= 0;
}
static inline FiBits1
foamc_Int32_IsZero(FiBits32 a)
{
        return foamc_Int32_EQ(a, 0);
}
static inline FiBits1
foamc_Int32_IsNeg(FiBits32 a)
{
        return foamc_Int32_LT(a, 0);
}
static inline FiBits1
foamc_Int32_IsPos(FiBits32 a)
{
        return foamc_Int32_GT(a, 0);
}
static inline FiBits16
foamc_Int16_Add(FiBits16 a, FiBits16 b)
{
        return foamc_i16_add(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Int16_Sub(FiBits16 a, FiBits16 b)
{
        return foamc_i16_sub(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Int16_Mul(FiBits16 a, FiBits16 b)
{
        return foamc_i16_mul(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Int16_Neg(FiBits16 a)
{
        return foamc_i16_neg(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Int16_NegSat(FiBits16 a)
{
        return foamc_i16_neg(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits16
foamc_Int16_Abs(FiBits16 a)
{
        return foamc_i16_abs(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Int16_AbsSat(FiBits16 a)
{
        return foamc_i16_abs(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits16
foamc_Int16_Min(FiBits16 a, FiBits16 b)
{
        return foamc_Int16_LE(a, b) ? a : b;
}
static inline FiBits16
foamc_Int16_Max(FiBits16 a, FiBits16 b)
{
        return foamc_Int16_GE(a, b) ? a : b;
}
static inline FiBits16
foamc_Nat16_Add(FiBits16 a, FiBits16 b)
{
        return foamc_i16_add(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Nat16_Sub(FiBits16 a, FiBits16 b)
{
        return foamc_i16_sub(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Nat16_Mul(FiBits16 a, FiBits16 b)
{
        return foamc_i16_mul(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits16
foamc_Nat16_Min(FiBits16 a, FiBits16 b)
{
        return foamc_Nat16_LE(a, b) ? a : b;
}
static inline FiBits16
foamc_Nat16_Max(FiBits16 a, FiBits16 b)
{
        return foamc_Nat16_GE(a, b) ? a : b;
}
static inline void
foamc_Int16_Div(FiBits16 a, FiBits16 b, FiBits16 *q, FiBits16 *r)
{
        foamc_i16_division d;
        foamc_require_division_status(foamc_i16_div(a, b, FOAMC_SIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits16
foamc_Int16_Quo(FiBits16 a, FiBits16 b)
{
        FiBits16 q, r;
        foamc_Int16_Div(a, b, &q, &r);
        return q;
}
static inline FiBits16
foamc_Int16_Rem(FiBits16 a, FiBits16 b)
{
        FiBits16 q, r;
        foamc_Int16_Div(a, b, &q, &r);
        return r;
}
static inline FiBits16
foamc_Int16_Mod(FiBits16 a, FiBits16 b)
{
        FiBits16 r;
        foamc_require_division_status(foamc_i16_mod(a, b, FOAMC_SIGNED, &r));
        return r;
}
static inline void
foamc_Nat16_Div(FiBits16 a, FiBits16 b, FiBits16 *q, FiBits16 *r)
{
        foamc_i16_division d;
        foamc_require_division_status(foamc_i16_div(a, b, FOAMC_UNSIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits16
foamc_Nat16_Quo(FiBits16 a, FiBits16 b)
{
        FiBits16 q, r;
        foamc_Nat16_Div(a, b, &q, &r);
        return q;
}
static inline FiBits16
foamc_Nat16_Rem(FiBits16 a, FiBits16 b)
{
        FiBits16 q, r;
        foamc_Nat16_Div(a, b, &q, &r);
        return r;
}
static inline FiBits16
foamc_Nat16_Mod(FiBits16 a, FiBits16 b)
{
        FiBits16 r;
        foamc_require_division_status(foamc_i16_mod(a, b, FOAMC_UNSIGNED, &r));
        return r;
}

static inline FiBits32
foamc_Int32_Add(FiBits32 a, FiBits32 b)
{
        return foamc_i32_add(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline foamc_arithmetic_result
foamc_checked_integer_binary(FiBits128 a, FiBits128 b, unsigned width,
                             foamc_signedness sign, unsigned subtract)
{
        foamc_arithmetic_result r;
        foamc_status s = subtract == 0   ? foamc_integer_add(a, b, width, sign,
                                                             FOAMC_CHECKED, &r)
                         : subtract == 1 ? foamc_integer_sub(a, b, width, sign,
                                                             FOAMC_CHECKED, &r)
                                         : foamc_integer_mul(a, b, width, sign,
                                                             FOAMC_CHECKED, &r);
        foamc_require_status(s);
        return r;
}
#define FOAMC_CHECKED_BINARY(K, W, T, S)                                       \
        static inline void foamc_##K##W##_AddChk(T a, T b, T *value,           \
                                                 FiBits1 *valid)               \
        {                                                                      \
                foamc_i##W##_result r =                                        \
                        foamc_i##W##_add(a, b, S, FOAMC_CHECKED);              \
                if (value)                                                     \
                        *value = r.overflow ? (T) 0 : r.value;                 \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##W##_SubChk(T a, T b, T *value,           \
                                                 FiBits1 *valid)               \
        {                                                                      \
                foamc_i##W##_result r =                                        \
                        foamc_i##W##_sub(a, b, S, FOAMC_CHECKED);              \
                if (value)                                                     \
                        *value = r.overflow ? (T) 0 : r.value;                 \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##W##_MulChk(T a, T b, T *value,           \
                                                 FiBits1 *valid)               \
        {                                                                      \
                foamc_i##W##_result r =                                        \
                        foamc_i##W##_mul(a, b, S, FOAMC_CHECKED);              \
                if (value)                                                     \
                        *value = r.overflow ? (T) 0 : r.value;                 \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }
FOAMC_CHECKED_BINARY(Int, 16, FiBits16, FOAMC_SIGNED)
FOAMC_CHECKED_BINARY(Nat, 16, FiBits16, FOAMC_UNSIGNED)
FOAMC_CHECKED_BINARY(Int, 32, FiBits32, FOAMC_SIGNED)
FOAMC_CHECKED_BINARY(Nat, 32, FiBits32, FOAMC_UNSIGNED)
FOAMC_CHECKED_BINARY(Int, 64, FiBits64, FOAMC_SIGNED)
FOAMC_CHECKED_BINARY(Nat, 64, FiBits64, FOAMC_UNSIGNED)
#undef FOAMC_CHECKED_BINARY
#define FOAMC_CHECKED_UNARY(K, W, T)                                           \
        static inline void foamc_##K##W##_NegChk(T a, T *value,                \
                                                 FiBits1 *valid)               \
        {                                                                      \
                foamc_arithmetic_result r;                                     \
                foamc_require_status(                                          \
                        foamc_integer_neg(foamc_make((uint64_t) a, 0), W,      \
                                          FOAMC_SIGNED, FOAMC_CHECKED, &r));   \
                if (value)                                                     \
                        *value = r.overflow ? (T) 0 : (T) r.value.lo;          \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##W##_AbsChk(T a, T *value,                \
                                                 FiBits1 *valid)               \
        {                                                                      \
                foamc_arithmetic_result r;                                     \
                foamc_require_status(                                          \
                        foamc_integer_abs(foamc_make((uint64_t) a, 0), W,      \
                                          FOAMC_SIGNED, FOAMC_CHECKED, &r));   \
                if (value)                                                     \
                        *value = r.overflow ? (T) 0 : (T) r.value.lo;          \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }
FOAMC_CHECKED_UNARY(Int, 16, FiBits16)
FOAMC_CHECKED_UNARY(Int, 32, FiBits32)
FOAMC_CHECKED_UNARY(Int, 64, FiBits64)
#undef FOAMC_CHECKED_UNARY
#define FOAMC_CHECKED_UNARY128(K)                                              \
        static inline void foamc_##K##128_NegChk(                              \
                FiBits128 a, FiBits128 * value, FiBits1 * valid)               \
        {                                                                      \
                foamc_arithmetic_result r;                                     \
                foamc_require_status(foamc_integer_neg(a, 128, FOAMC_SIGNED,   \
                                                       FOAMC_CHECKED, &r));    \
                if (value)                                                     \
                        *value = r.overflow ? foamc_make(0, 0) : r.value;      \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##128_AbsChk(                              \
                FiBits128 a, FiBits128 * value, FiBits1 * valid)               \
        {                                                                      \
                foamc_arithmetic_result r;                                     \
                foamc_require_status(foamc_integer_abs(a, 128, FOAMC_SIGNED,   \
                                                       FOAMC_CHECKED, &r));    \
                if (value)                                                     \
                        *value = r.overflow ? foamc_make(0, 0) : r.value;      \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }
FOAMC_CHECKED_UNARY128(Int)
#undef FOAMC_CHECKED_UNARY128
#define FOAMC_CHECKED_BINARY128(K, S)                                          \
        static inline void foamc_##K##128_AddChk(                              \
                FiBits128 a, FiBits128 b, FiBits128 * value, FiBits1 * valid)  \
        {                                                                      \
                foamc_arithmetic_result r =                                    \
                        foamc_checked_integer_binary(a, b, 128, S, 0);         \
                if (value)                                                     \
                        *value = r.overflow ? foamc_make(0, 0) : r.value;      \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##128_SubChk(                              \
                FiBits128 a, FiBits128 b, FiBits128 * value, FiBits1 * valid)  \
        {                                                                      \
                foamc_arithmetic_result r =                                    \
                        foamc_checked_integer_binary(a, b, 128, S, 1);         \
                if (value)                                                     \
                        *value = r.overflow ? foamc_make(0, 0) : r.value;      \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }                                                                      \
        static inline void foamc_##K##128_MulChk(                              \
                FiBits128 a, FiBits128 b, FiBits128 * value, FiBits1 * valid)  \
        {                                                                      \
                foamc_arithmetic_result r =                                    \
                        foamc_checked_integer_binary(a, b, 128, S, 2);         \
                if (value)                                                     \
                        *value = r.overflow ? foamc_make(0, 0) : r.value;      \
                if (valid)                                                     \
                        *valid = (FiBits1) !r.overflow;                        \
        }
FOAMC_CHECKED_BINARY128(Int, FOAMC_SIGNED)
FOAMC_CHECKED_BINARY128(Nat, FOAMC_UNSIGNED)
#undef FOAMC_CHECKED_BINARY128
static inline FiBits32
foamc_Int32_Sub(FiBits32 a, FiBits32 b)
{
        return foamc_i32_sub(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Int32_Mul(FiBits32 a, FiBits32 b)
{
        return foamc_i32_mul(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Int32_Neg(FiBits32 a)
{
        return foamc_i32_neg(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Int32_NegSat(FiBits32 a)
{
        return foamc_i32_neg(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits32
foamc_Int32_Abs(FiBits32 a)
{
        return foamc_i32_abs(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Int32_AbsSat(FiBits32 a)
{
        return foamc_i32_abs(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits32
foamc_Int32_Min(FiBits32 a, FiBits32 b)
{
        return foamc_Int32_LE(a, b) ? a : b;
}
static inline FiBits32
foamc_Int32_Max(FiBits32 a, FiBits32 b)
{
        return foamc_Int32_GE(a, b) ? a : b;
}
static inline long
foamc_Nat32_Cmp(FiBits32 a, FiBits32 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat32_EQ(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat32_NE(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat32_LT(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat32_LE(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat32_GT(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat32_GE(FiBits32 a, FiBits32 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat32_IsZero(FiBits32 a)
{
        return foamc_Nat32_EQ(a, 0);
}
static inline FiBits32
foamc_Nat32_Add(FiBits32 a, FiBits32 b)
{
        return foamc_i32_add(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Nat32_Sub(FiBits32 a, FiBits32 b)
{
        return foamc_i32_sub(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Nat32_Mul(FiBits32 a, FiBits32 b)
{
        return foamc_i32_mul(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits32
foamc_Nat32_Min(FiBits32 a, FiBits32 b)
{
        return foamc_Nat32_LE(a, b) ? a : b;
}
static inline FiBits32
foamc_Nat32_Max(FiBits32 a, FiBits32 b)
{
        return foamc_Nat32_GE(a, b) ? a : b;
}
static inline FiBits32
foamc_Convert32_IntToNatSat(FiBits32 a)
{
        return foamc_i32_to_nat_sat(a);
}
static inline FiBits32
foamc_Convert32_NatToIntSat(FiBits32 a)
{
        return foamc_n32_to_int_sat(a);
}
static inline FiBits64
foamc_Bits64_Not(FiBits64 a)
{
        return foamc_b64_not(a);
}
static inline FiBits64
foamc_Bits64_And(FiBits64 a, FiBits64 b)
{
        return foamc_b64_and(a, b);
}
static inline FiBits64
foamc_Bits64_Or(FiBits64 a, FiBits64 b)
{
        return foamc_b64_or(a, b);
}
static inline FiBits64
foamc_Bits64_Xor(FiBits64 a, FiBits64 b)
{
        return foamc_b64_xor(a, b);
}
static inline FiBits64
foamc_Bits64_AndNot(FiBits64 a, FiBits64 b)
{
        return foamc_b64_andnot(a, b);
}
static inline FiBits64
foamc_Bits64_OrNot(FiBits64 a, FiBits64 b)
{
        return foamc_b64_ornot(a, b);
}
static inline FiBits64
foamc_Bits64_Nand(FiBits64 a, FiBits64 b)
{
        return foamc_b64_nand(a, b);
}
static inline FiBits64
foamc_Bits64_Nor(FiBits64 a, FiBits64 b)
{
        return foamc_b64_nor(a, b);
}
static inline FiBits64
foamc_Bits64_Xnor(FiBits64 a, FiBits64 b)
{
        return foamc_b64_xnor(a, b);
}
static inline FiBits64
foamc_Bits64_Reverse1(FiBits64 a)
{
        return foamc_b64_reverse1(a);
}
static inline FiBits64
foamc_Bits64_Reverse8(FiBits64 a)
{
        return foamc_b64_reverse8(a);
}
static inline FiBits64
foamc_Bits64_Compress(FiBits64 a, FiBits64 b)
{
        return (FiBits64) (foamc_compress(foamc_make(a, 0), foamc_make(b, 0),
                                          64))
                .lo;
}
static inline FiBits64
foamc_Bits64_Expand(FiBits64 a, FiBits64 b)
{
        return (FiBits64) (foamc_expand(foamc_make(a, 0), foamc_make(b, 0), 64))
                .lo;
}
static inline FiBits1
foamc_Bits64_EQ(FiBits64 a, FiBits64 b)
{
        return (a == b);
}
static inline FiBits1
foamc_Bits64_NE(FiBits64 a, FiBits64 b)
{
        return !(a == b);
}
static inline FiBits64
foamc_Bits64_Concat(FiBits32 a, FiBits32 b)
{
        return (FiBits64) (((FiBits64) a << 32) | b);
}
static inline long
foamc_Int64_Cmp(FiBits64 a, FiBits64 b)
{
        return (long) (((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                        (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                       ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                        (FiBits64) (b ^ ((FiBits64) 1 << 63))));
}
static inline FiBits1
foamc_Int64_EQ(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c == 0;
}
static inline FiBits1
foamc_Int64_NE(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c != 0;
}
static inline FiBits1
foamc_Int64_LT(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c < 0;
}
static inline FiBits1
foamc_Int64_LE(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c <= 0;
}
static inline FiBits1
foamc_Int64_GT(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c > 0;
}
static inline FiBits1
foamc_Int64_GE(FiBits64 a, FiBits64 b)
{
        int c = ((FiBits64) (a ^ ((FiBits64) 1 << 63)) >
                 (FiBits64) (b ^ ((FiBits64) 1 << 63))) -
                ((FiBits64) (a ^ ((FiBits64) 1 << 63)) <
                 (FiBits64) (b ^ ((FiBits64) 1 << 63)));
        return c >= 0;
}
static inline FiBits1
foamc_Int64_IsZero(FiBits64 a)
{
        return foamc_Int64_EQ(a, 0);
}
static inline FiBits1
foamc_Int64_IsNeg(FiBits64 a)
{
        return foamc_Int64_LT(a, 0);
}
static inline FiBits1
foamc_Int64_IsPos(FiBits64 a)
{
        return foamc_Int64_GT(a, 0);
}
static inline FiBits64
foamc_Int64_Add(FiBits64 a, FiBits64 b)
{
        return foamc_i64_add(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Int64_Sub(FiBits64 a, FiBits64 b)
{
        return foamc_i64_sub(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Int64_Mul(FiBits64 a, FiBits64 b)
{
        return foamc_i64_mul(a, b, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Int64_Neg(FiBits64 a)
{
        return foamc_i64_neg(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Int64_NegSat(FiBits64 a)
{
        return foamc_i64_neg(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits64
foamc_Int64_Abs(FiBits64 a)
{
        return foamc_i64_abs(a, FOAMC_SIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Int64_AbsSat(FiBits64 a)
{
        return foamc_i64_abs(a, FOAMC_SIGNED, FOAMC_SATURATE).value;
}
static inline FiBits64
foamc_Int64_Min(FiBits64 a, FiBits64 b)
{
        return foamc_Int64_LE(a, b) ? a : b;
}
static inline FiBits64
foamc_Int64_Max(FiBits64 a, FiBits64 b)
{
        return foamc_Int64_GE(a, b) ? a : b;
}
static inline long
foamc_Nat64_Cmp(FiBits64 a, FiBits64 b)
{
        return (long) ((a > b) ? 1 : ((a < b) ? -1 : 0));
}
static inline FiBits1
foamc_Nat64_EQ(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c == 0;
}
static inline FiBits1
foamc_Nat64_NE(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c != 0;
}
static inline FiBits1
foamc_Nat64_LT(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c < 0;
}
static inline FiBits1
foamc_Nat64_LE(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c <= 0;
}
static inline FiBits1
foamc_Nat64_GT(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c > 0;
}
static inline FiBits1
foamc_Nat64_GE(FiBits64 a, FiBits64 b)
{
        int c = (a > b) - (a < b);
        return c >= 0;
}
static inline FiBits1
foamc_Nat64_IsZero(FiBits64 a)
{
        return foamc_Nat64_EQ(a, 0);
}
static inline FiBits64
foamc_Nat64_Add(FiBits64 a, FiBits64 b)
{
        return foamc_i64_add(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Nat64_Sub(FiBits64 a, FiBits64 b)
{
        return foamc_i64_sub(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Nat64_Mul(FiBits64 a, FiBits64 b)
{
        return foamc_i64_mul(a, b, FOAMC_UNSIGNED, FOAMC_WRAP).value;
}
static inline FiBits64
foamc_Nat64_Min(FiBits64 a, FiBits64 b)
{
        return foamc_Nat64_LE(a, b) ? a : b;
}
static inline FiBits64
foamc_Nat64_Max(FiBits64 a, FiBits64 b)
{
        return foamc_Nat64_GE(a, b) ? a : b;
}
static inline FiBits64
foamc_Convert64_IntToNatSat(FiBits64 a)
{
        return foamc_i64_to_nat_sat(a);
}
static inline FiBits64
foamc_Convert64_NatToIntSat(FiBits64 a)
{
        return foamc_n64_to_int_sat(a);
}
static inline FiBits128
foamc_Bits128_Not(FiBits128 a)
{
        return foamc_b128_not(a);
}
static inline FiBits128
foamc_Bits128_And(FiBits128 a, FiBits128 b)
{
        return foamc_b128_and(a, b);
}
static inline FiBits128
foamc_Bits128_Or(FiBits128 a, FiBits128 b)
{
        return foamc_b128_or(a, b);
}
static inline FiBits128
foamc_Bits128_Xor(FiBits128 a, FiBits128 b)
{
        return foamc_b128_xor(a, b);
}
static inline FiBits128
foamc_Bits128_AndNot(FiBits128 a, FiBits128 b)
{
        return foamc_b128_andnot(a, b);
}
static inline FiBits128
foamc_Bits128_OrNot(FiBits128 a, FiBits128 b)
{
        return foamc_b128_ornot(a, b);
}
static inline FiBits128
foamc_Bits128_Nand(FiBits128 a, FiBits128 b)
{
        return foamc_b128_nand(a, b);
}
static inline FiBits128
foamc_Bits128_Nor(FiBits128 a, FiBits128 b)
{
        return foamc_b128_nor(a, b);
}
static inline FiBits128
foamc_Bits128_Xnor(FiBits128 a, FiBits128 b)
{
        return foamc_b128_xnor(a, b);
}
static inline FiBits128
foamc_Bits128_Reverse1(FiBits128 a)
{
        return foamc_b128_reverse1(a);
}
static inline FiBits128
foamc_Bits128_Reverse8(FiBits128 a)
{
        return foamc_b128_reverse8(a);
}
static inline FiBits128
foamc_Bits128_Compress(FiBits128 a, FiBits128 b)
{
        return foamc_compress(a, b, 128);
}
static inline FiBits128
foamc_Bits128_Expand(FiBits128 a, FiBits128 b)
{
        return foamc_expand(a, b, 128);
}
static inline FiBits1
foamc_Bits128_EQ(FiBits128 a, FiBits128 b)
{
        return (foamc_equal(a, b));
}
static inline FiBits1
foamc_Bits128_NE(FiBits128 a, FiBits128 b)
{
        return !(foamc_equal(a, b));
}
/* The public carrier is {low,high}; Concat's mathematical operands are
 * (high,low). A local aggregate lets C scalar replacement retain both words
 * in registers instead of calling the externally compiled constructor. */
static inline FiBits128
foamc_Bits128_Concat(FiBits64 a, FiBits64 b)
{
        FiBits128 r = {b, a};
        return r;
}
static inline long
foamc_Int128_Cmp(FiBits128 a, FiBits128 b)
{
        return (long) foamc_compare(a, b, 128, FOAMC_SIGNED);
}
static inline FiBits1
foamc_Int128_EQ(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c == 0;
}
static inline FiBits1
foamc_Int128_NE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c != 0;
}
static inline FiBits1
foamc_Int128_LT(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c < 0;
}
static inline FiBits1
foamc_Int128_LE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c <= 0;
}
static inline FiBits1
foamc_Int128_GT(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c > 0;
}
static inline FiBits1
foamc_Int128_GE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_SIGNED);
        return c >= 0;
}
static inline FiBits1
foamc_Int128_IsZero(FiBits128 a)
{
        FiBits128 zero = {0, 0};
        return foamc_Int128_EQ(a, zero);
}
static inline FiBits1
foamc_Int128_IsNeg(FiBits128 a)
{
        FiBits128 zero = {0, 0};
        return foamc_Int128_LT(a, zero);
}
static inline FiBits1
foamc_Int128_IsPos(FiBits128 a)
{
        FiBits128 zero = {0, 0};
        return foamc_Int128_GT(a, zero);
}
static inline FiBits128
foamc_Int128_Add(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_add(a, b, 128, FOAMC_SIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_AddSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_add(a, b, 128, FOAMC_SIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_Sub(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_sub(a, b, 128, FOAMC_SIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_SubSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_sub(a, b, 128, FOAMC_SIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_Mul(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_mul(a, b, 128, FOAMC_SIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_MulSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_mul(a, b, 128, FOAMC_SIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_Neg(FiBits128 a)
{
        foamc_arithmetic_result r;
        foamc_integer_neg(a, 128, FOAMC_SIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_NegSat(FiBits128 a)
{
        foamc_arithmetic_result r;
        foamc_integer_neg(a, 128, FOAMC_SIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_Abs(FiBits128 a)
{
        foamc_arithmetic_result r;
        foamc_integer_abs(a, 128, FOAMC_SIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_AbsSat(FiBits128 a)
{
        foamc_arithmetic_result r;
        foamc_integer_abs(a, 128, FOAMC_SIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Int128_Min(FiBits128 a, FiBits128 b)
{
        return foamc_Int128_LE(a, b) ? a : b;
}
static inline FiBits128
foamc_Int128_Max(FiBits128 a, FiBits128 b)
{
        return foamc_Int128_GE(a, b) ? a : b;
}
static inline long
foamc_Nat128_Cmp(FiBits128 a, FiBits128 b)
{
        return (long) foamc_compare(a, b, 128, FOAMC_UNSIGNED);
}
static inline FiBits1
foamc_Nat128_EQ(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c == 0;
}
static inline FiBits1
foamc_Nat128_NE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c != 0;
}
static inline FiBits1
foamc_Nat128_LT(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c < 0;
}
static inline FiBits1
foamc_Nat128_LE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c <= 0;
}
static inline FiBits1
foamc_Nat128_GT(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c > 0;
}
static inline FiBits1
foamc_Nat128_GE(FiBits128 a, FiBits128 b)
{
        int c = foamc_compare(a, b, 128, FOAMC_UNSIGNED);
        return c >= 0;
}
static inline FiBits1
foamc_Nat128_IsZero(FiBits128 a)
{
        FiBits128 zero = {0, 0};
        return foamc_Nat128_EQ(a, zero);
}
static inline FiBits128
foamc_Nat128_Add(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_add(a, b, 128, FOAMC_UNSIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_AddSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_add(a, b, 128, FOAMC_UNSIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_Sub(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_sub(a, b, 128, FOAMC_UNSIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_SubSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_sub(a, b, 128, FOAMC_UNSIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_Mul(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_mul(a, b, 128, FOAMC_UNSIGNED, FOAMC_WRAP, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_MulSat(FiBits128 a, FiBits128 b)
{
        foamc_arithmetic_result r;
        foamc_integer_mul(a, b, 128, FOAMC_UNSIGNED, FOAMC_SATURATE, &r);
        return r.value;
}
static inline FiBits128
foamc_Nat128_Min(FiBits128 a, FiBits128 b)
{
        return foamc_Nat128_LE(a, b) ? a : b;
}
static inline FiBits128
foamc_Nat128_Max(FiBits128 a, FiBits128 b)
{
        return foamc_Nat128_GE(a, b) ? a : b;
}

/* Power-of-two operations take an unsigned Nat64 exponent. The shared kernel
 * handles counts >= width without forming an oversized C shift. */
#define FOAMC_POW2_ADAPTER(W, T)                                               \
        static inline T foamc_Int##W##_Mul2n(T a, FiBits64 n)                  \
        {                                                                      \
                return (T) foamc_integer_mul2n(foamc_make((uint64_t) a, 0), n, \
                                               W)                              \
                        .lo;                                                   \
        }                                                                      \
        static inline T foamc_Nat##W##_Mul2n(T a, FiBits64 n)                  \
        {                                                                      \
                return (T) foamc_integer_mul2n(foamc_make((uint64_t) a, 0), n, \
                                               W)                              \
                        .lo;                                                   \
        }                                                                      \
        static inline T foamc_Int##W##_Quo2n(T a, FiBits64 n)                  \
        {                                                                      \
                return (T) foamc_integer_quo2n(foamc_make((uint64_t) a, 0), n, \
                                               W, FOAMC_SIGNED)                \
                        .lo;                                                   \
        }                                                                      \
        static inline T foamc_Nat##W##_Quo2n(T a, FiBits64 n)                  \
        {                                                                      \
                return (T) foamc_integer_quo2n(foamc_make((uint64_t) a, 0), n, \
                                               W, FOAMC_UNSIGNED)              \
                        .lo;                                                   \
        }
FOAMC_POW2_ADAPTER(16, FiBits16)
FOAMC_POW2_ADAPTER(32, FiBits32)
FOAMC_POW2_ADAPTER(64, FiBits64)
#undef FOAMC_POW2_ADAPTER
static inline FiBits128
foamc_Int128_Mul2n(FiBits128 a, FiBits64 n)
{
        return foamc_integer_mul2n(a, n, 128);
}
static inline FiBits128
foamc_Nat128_Mul2n(FiBits128 a, FiBits64 n)
{
        return foamc_integer_mul2n(a, n, 128);
}
static inline FiBits128
foamc_Int128_Quo2n(FiBits128 a, FiBits64 n)
{
        return foamc_integer_quo2n(a, n, 128, FOAMC_SIGNED);
}
static inline FiBits128
foamc_Nat128_Quo2n(FiBits128 a, FiBits64 n)
{
        return foamc_integer_quo2n(a, n, 128, FOAMC_UNSIGNED);
}
static inline FiBits128
foamc_Convert128_IntToNatSat(FiBits128 a)
{
        FiBits128 limit = {0, 0};
        return (a.hi >> 63) ? limit : a;
}
static inline FiBits128
foamc_Convert128_NatToIntSat(FiBits128 a)
{
        FiBits128 limit = {UINT64_MAX, UINT64_C(0x7fffffffffffffff)};
        return (a.hi >> 63) ? limit : a;
}
static inline float
foamc_Flo32_Add(float a, float b)
{
        return foamc_f32_add(a, b);
}
static inline float
foamc_Flo32_Sub(float a, float b)
{
        return foamc_f32_sub(a, b);
}
static inline float
foamc_Flo32_Mul(float a, float b)
{
        return foamc_f32_mul(a, b);
}
static inline float
foamc_Flo32_Div(float a, float b)
{
        return foamc_f32_div(a, b);
}
static inline float
foamc_Flo32_Neg(float a)
{
        return foamc_f32_neg(a);
}
static inline float
foamc_Flo32_Abs(float a)
{
        return foamc_f32_abs(a);
}
static inline float
foamc_Flo32_Sqrt(float a)
{
        return foamc_f32_sqrt(a);
}
static inline float
foamc_Flo32_MinVal(void)
{
        return -FLT_MAX;
}
static inline FiBits1
foamc_Flo32_EQ(float a, float b)
{
        return a == b;
}
static inline FiBits1
foamc_Flo32_NE(float a, float b)
{
        return a != b;
}
static inline FiBits1
foamc_Flo32_LT(float a, float b)
{
        return a < b;
}
static inline FiBits1
foamc_Flo32_LE(float a, float b)
{
        return a <= b;
}
static inline FiBits1
foamc_Flo32_GT(float a, float b)
{
        return a > b;
}
static inline FiBits1
foamc_Flo32_GE(float a, float b)
{
        return a >= b;
}
static inline double
foamc_Flo64_Add(double a, double b)
{
        return foamc_f64_add(a, b);
}
static inline double
foamc_Flo64_Sub(double a, double b)
{
        return foamc_f64_sub(a, b);
}
static inline double
foamc_Flo64_Mul(double a, double b)
{
        return foamc_f64_mul(a, b);
}
static inline double
foamc_Flo64_Div(double a, double b)
{
        return foamc_f64_div(a, b);
}
static inline double
foamc_Flo64_Neg(double a)
{
        return foamc_f64_neg(a);
}
static inline double
foamc_Flo64_Abs(double a)
{
        return foamc_f64_abs(a);
}
static inline double
foamc_Flo64_Sqrt(double a)
{
        return foamc_f64_sqrt(a);
}
static inline double
foamc_Flo64_MinVal(void)
{
        return -DBL_MAX;
}
static inline FiBits1
foamc_Flo64_EQ(double a, double b)
{
        return a == b;
}
static inline FiBits1
foamc_Flo64_NE(double a, double b)
{
        return a != b;
}
static inline FiBits1
foamc_Flo64_LT(double a, double b)
{
        return a < b;
}
static inline FiBits1
foamc_Flo64_LE(double a, double b)
{
        return a <= b;
}
static inline FiBits1
foamc_Flo64_GT(double a, double b)
{
        return a > b;
}
static inline FiBits1
foamc_Flo64_GE(double a, double b)
{
        return a >= b;
}
static inline int32_t
foamc_signed16_value(FiBits16 a)
{
        uint32_t v = (uint32_t) a & UINT32_C(0xffff);
        return (v & UINT32_C(0x8000)) ? (int32_t) v - INT32_C(65536)
                                      : (int32_t) v;
}
static inline int64_t
foamc_signed32_value(FiBits32 a)
{
        uint64_t v = (uint64_t) a & UINT64_C(0xffffffff);
        return (v & UINT64_C(0x80000000)) ? (int64_t) v - INT64_C(4294967296)
                                          : (int64_t) v;
}
static inline float
foamc_Int16ToFlo32(FiBits16 a)
{
        return (float) foamc_signed16_value(a);
}
static inline float
foamc_Nat16ToFlo32(FiBits16 a)
{
        return (float) ((uint32_t) a & UINT32_C(0xffff));
}
static inline double
foamc_Int16ToFlo64(FiBits16 a)
{
        return (double) foamc_signed16_value(a);
}
static inline double
foamc_Nat16ToFlo64(FiBits16 a)
{
        return (double) ((uint32_t) a & UINT32_C(0xffff));
}
static inline double
foamc_Int32ToFlo64(FiBits32 a)
{
        return (double) foamc_signed32_value(a);
}
static inline double
foamc_Nat32ToFlo64(FiBits32 a)
{
        return (double) ((uint64_t) a & UINT64_C(0xffffffff));
}
static inline void
foamc_require_conversion_status(foamc_status status)
{
        if (status == FOAMC_CONVERSION_ERROR)
                fiRaiseException((unsigned long) "FOAM-CONVERSION-ERROR");
        foamc_require_status(status);
}
static inline uint64_t
foamc_convert_ieee_format(uint64_t input, unsigned source_width,
                          unsigned target_width)
{
        foamc_float128 wide;
        uint64_t       output = 0;
        int ok = foamc_f128_from_ieee_bits(input, source_width, &wide) &&
                 foamc_f128_to_ieee_bits(wide, target_width, &output);
        foamc_require_conversion_status(ok ? FOAMC_OK : FOAMC_BAD_WIDTH);
        return output;
}
static inline foamc_bits128
foamc_pack_float_conversion32(FiBits32 a)
{
        return foamc_make(a, 0);
}
static inline foamc_bits128
foamc_pack_float_conversion64(FiBits64 a)
{
        return foamc_make(a, 0);
}
static inline foamc_bits128
foamc_pack_float_conversion128(FiBits128 a)
{
        return a;
}
static inline FiBits16
foamc_unpack_float_conversion16(foamc_bits128 a)
{
        return (FiBits16) a.lo;
}
static inline FiBits32
foamc_unpack_float_conversion32(foamc_bits128 a)
{
        return (FiBits32) a.lo;
}
static inline FiBits64
foamc_unpack_float_conversion64(foamc_bits128 a)
{
        return (FiBits64) a.lo;
}
static inline FiBits128
foamc_unpack_float_conversion128(foamc_bits128 a)
{
        return a;
}
#define FOAMC_INT_FLOAT_BODY(T, W, S, FW, R, P)                                \
        uint64_t      bits = 0;                                                \
        foamc_bits128 x = foamc_pack_float_conversion##W(a);                   \
        foamc_require_conversion_status(                                       \
                foamc_integer_to_float_bits(x, W, S, FW, R, P, &bits));        \
        return FW == 32 ? foamc_bits32_bitcast_float((uint32_t) bits)          \
                        : foamc_bits64_bitcast_float(bits)
#define FOAMC_INT_FLOAT(NAME, T, W, S, FW, RT)                                 \
        static inline RT foamc_##NAME(T a)                                     \
        {                                                                      \
                FOAMC_INT_FLOAT_BODY(T, W, S, FW, FOAMC_ROUND_NEAREST,         \
                                     FOAMC_CONVERT_IEEE);                      \
        }
#define FOAMC_INT_FLOAT_RND(NAME, T, W, S, FW, RT)                             \
        static inline RT foamc_##NAME(T a, long rnd)                           \
        {                                                                      \
                FOAMC_INT_FLOAT_BODY(T, W, S, FW, (foamc_rounding_mode) rnd,   \
                                     FOAMC_CONVERT_IEEE);                      \
        }
#define FOAMC_INT_FLOAT_SAT(NAME, T, W, S, FW, RT)                             \
        static inline RT foamc_##NAME(T a)                                     \
        {                                                                      \
                FOAMC_INT_FLOAT_BODY(T, W, S, FW, FOAMC_ROUND_NEAREST,         \
                                     FOAMC_CONVERT_SATURATE);                  \
        }
#define FOAMC_DEFINE_INT_FLOAT32(K, W, T, S)                                   \
        FOAMC_INT_FLOAT(K##W##ToFlo32, T, W, S, 32, float)                     \
        FOAMC_INT_FLOAT_RND(K##W##ToFlo32Rnd, T, W, S, 32, float)              \
        FOAMC_INT_FLOAT_RND(K##W##ToFlo64Rnd, T, W, S, 64, double)
#define FOAMC_DEFINE_INT_FLOAT64(K, W, T, S)                                   \
        FOAMC_INT_FLOAT(K##W##ToFlo32, T, W, S, 32, float)                     \
        FOAMC_INT_FLOAT_RND(K##W##ToFlo32Rnd, T, W, S, 32, float)              \
        FOAMC_INT_FLOAT(K##W##ToFlo64, T, W, S, 64, double)                    \
        FOAMC_INT_FLOAT_RND(K##W##ToFlo64Rnd, T, W, S, 64, double)
FOAMC_DEFINE_INT_FLOAT32(Int, 32, FiBits32, FOAMC_SIGNED)
FOAMC_DEFINE_INT_FLOAT32(Nat, 32, FiBits32, FOAMC_UNSIGNED)
FOAMC_DEFINE_INT_FLOAT64(Int, 64, FiBits64, FOAMC_SIGNED)
FOAMC_DEFINE_INT_FLOAT64(Nat, 64, FiBits64, FOAMC_UNSIGNED)
FOAMC_DEFINE_INT_FLOAT64(Int, 128, FiBits128, FOAMC_SIGNED)
FOAMC_DEFINE_INT_FLOAT64(Nat, 128, FiBits128, FOAMC_UNSIGNED)
FOAMC_INT_FLOAT_SAT(Nat128ToFlo32Sat, FiBits128, 128, FOAMC_UNSIGNED, 32, float)
static inline FiBits128
foamc_Int16ToFlo128(FiBits16 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 16, FOAMC_SIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Nat16ToFlo128(FiBits16 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 16, FOAMC_UNSIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Int32ToFlo128(FiBits32 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 32, FOAMC_SIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Nat32ToFlo128(FiBits32 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 32, FOAMC_UNSIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Int64ToFlo128(FiBits64 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 64, FOAMC_SIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Nat64ToFlo128(FiBits64 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(foamc_integer_to_float128_bits(
                foamc_make(a, 0), 64, FOAMC_UNSIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Int128ToFlo128(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_integer_to_float128_bits(a, 128, FOAMC_SIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Nat128ToFlo128(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_integer_to_float128_bits(a, 128, FOAMC_UNSIGNED, &out));
        return out;
}
#undef FOAMC_DEFINE_INT_FLOAT64
#undef FOAMC_DEFINE_INT_FLOAT32
#undef FOAMC_INT_FLOAT_SAT
#undef FOAMC_INT_FLOAT_RND
#undef FOAMC_INT_FLOAT
#undef FOAMC_INT_FLOAT_BODY
static inline float
foamc_Flo64ToFlo32(double a)
{
        uint64_t out;
        foamc_require_conversion_status(foamc_float_convert_bits(
                foamc_float64_bitcast_bits(a), 64, 32, FOAMC_ROUND_NEAREST,
                FOAMC_CONVERT_IEEE, &out));
        return foamc_bits32_bitcast_float((uint32_t) out);
}
static inline float
foamc_Flo16ToFlo32(FiBits16 a)
{
        uint64_t out;
        foamc_require_conversion_status(foamc_float_convert_bits(
                a, 16, 32, FOAMC_ROUND_NEAREST, FOAMC_CONVERT_IEEE, &out));
        return foamc_bits32_bitcast_float((uint32_t) out);
}
static inline FiBits16
foamc_Flo32ToFlo16(float a)
{
        return (FiBits16) foamc_convert_ieee_format(
                foamc_float32_bitcast_bits(a), 32, 16);
}
static inline FiBits16
foamc_Flo64ToFlo16(double a)
{
        return (FiBits16) foamc_convert_ieee_format(
                foamc_float64_bitcast_bits(a), 64, 16);
}
static inline FiBits16
foamc_Flo128ToFlo16(FiBits128 a)
{
        uint64_t out;
        foamc_require_conversion_status(
                foamc_float128_to_float_bits(a, 16, &out));
        return (FiBits16) out;
}
static inline float
foamc_Flo128ToFlo32(FiBits128 a)
{
        uint64_t out;
        foamc_require_conversion_status(
                foamc_float128_to_float_bits(a, 32, &out));
        return foamc_bits32_bitcast_float((uint32_t) out);
}
static inline double
foamc_Flo16ToFlo64(FiBits16 a)
{
        uint64_t out = foamc_convert_ieee_format(a, 16, 64);
        return foamc_bits64_bitcast_float(out);
}
static inline double
foamc_Flo128ToFlo64(FiBits128 a)
{
        uint64_t out;
        foamc_require_conversion_status(
                foamc_float128_to_float_bits(a, 64, &out));
        return foamc_bits64_bitcast_float(out);
}
static inline FiBits128
foamc_Flo16ToFlo128(FiBits16 a)
{
        FiBits128 out;
        foamc_require_conversion_status(
                foamc_float_bits_to_float128(a, 16, &out));
        return out;
}
static inline FiBits128
foamc_Flo32ToFlo128(float a)
{
        FiBits128 out;
        foamc_require_conversion_status(foamc_float_bits_to_float128(
                foamc_float32_bitcast_bits(a), 32, &out));
        return out;
}
static inline FiBits128
foamc_Flo64ToFlo128(double a)
{
        FiBits128 out;
        foamc_require_conversion_status(foamc_float_bits_to_float128(
                foamc_float64_bitcast_bits(a), 64, &out));
        return out;
}
static inline float
foamc_Flo64ToFlo32Rnd(double a, long rnd)
{
        uint64_t out;
        foamc_require_conversion_status(foamc_float_convert_bits(
                foamc_float64_bitcast_bits(a), 64, 32,
                (foamc_rounding_mode) rnd, FOAMC_CONVERT_IEEE, &out));
        return foamc_bits32_bitcast_float((uint32_t) out);
}
static inline float
foamc_Flo64ToFlo32Sat(double a)
{
        uint64_t out;
        foamc_require_conversion_status(foamc_float_convert_bits(
                foamc_float64_bitcast_bits(a), 64, 32, FOAMC_ROUND_NEAREST,
                FOAMC_CONVERT_SATURATE, &out));
        return foamc_bits32_bitcast_float((uint32_t) out);
}
#define FOAMC_FLOAT_INT_BODY(FW, IW, S, R, P)                                  \
        foamc_bits128 out;                                                     \
        uint64_t      raw = FW == 32 ? foamc_float32_bitcast_bits(a)           \
                                     : foamc_float64_bitcast_bits(a);          \
        foamc_require_conversion_status(                                       \
                foamc_float_to_integer_bits(raw, FW, IW, S, R, P, &out));      \
        return foamc_unpack_float_conversion##IW(out)
#define FOAMC_FLOAT_INT(NAME, FT, FW, IW, S, RT)                               \
        static inline RT foamc_##NAME(FT a)                                    \
        {                                                                      \
                FOAMC_FLOAT_INT_BODY(FW, IW, S, FOAMC_ROUND_ZERO,              \
                                     FOAMC_CONVERT_IEEE);                      \
        }
#define FOAMC_FLOAT_INT_RND(NAME, FT, FW, IW, S, RT)                           \
        static inline RT foamc_##NAME(FT a, long rnd)                          \
        {                                                                      \
                FOAMC_FLOAT_INT_BODY(FW, IW, S, (foamc_rounding_mode) rnd,     \
                                     FOAMC_CONVERT_IEEE);                      \
        }
#define FOAMC_FLOAT_INT_SAT(NAME, FT, FW, IW, S, RT)                           \
        static inline RT foamc_##NAME(FT a)                                    \
        {                                                                      \
                FOAMC_FLOAT_INT_BODY(FW, IW, S, FOAMC_ROUND_ZERO,              \
                                     FOAMC_CONVERT_SATURATE);                  \
        }
static inline void
foamc_Flo64ToInt32Chk(double a, FiBits32 *value, FiBits1 *valid)
{
        foamc_bits128 out = foamc_make(0, 0);
        foamc_status  status = foamc_float_to_integer_bits(
                foamc_float64_bitcast_bits(a), 64, 32, FOAMC_SIGNED,
                FOAMC_ROUND_ZERO, FOAMC_CONVERT_IEEE, &out);
        if (status == FOAMC_CONVERSION_ERROR) {
                if (valid)
                        *valid = 0;
                if (value)
                        *value = 0;
                return;
        }
        foamc_require_conversion_status(status);
        if (valid)
                *valid = 1;
        if (value)
                *value = (FiBits32) out.lo;
}
#define FOAMC_FLOAT_INT_CHECKED(NAME, IW, T)                                   \
        static inline void foamc_##NAME(double a, T *value, FiBits1 *valid)    \
        {                                                                      \
                foamc_bits128 out = foamc_make(0, 0);                          \
                foamc_status  status = foamc_float_to_integer_bits(            \
                        foamc_float64_bitcast_bits(a), 64, IW, FOAMC_SIGNED,   \
                        FOAMC_ROUND_ZERO, FOAMC_CONVERT_IEEE, &out);           \
                if (status == FOAMC_CONVERSION_ERROR) {                        \
                        if (valid)                                             \
                                *valid = 0;                                    \
                        if (value)                                             \
                                *value = (T) 0;                                \
                        return;                                                \
                }                                                              \
                foamc_require_status(status);                                  \
                if (valid)                                                     \
                        *valid = 1;                                            \
                if (value)                                                     \
                        *value = (T) out.lo;                                   \
        }
FOAMC_FLOAT_INT_CHECKED(Flo64ToInt16Chk, 16, FiBits16)
FOAMC_FLOAT_INT_CHECKED(Flo64ToInt64Chk, 64, FiBits64)
#undef FOAMC_FLOAT_INT_CHECKED
static inline void
foamc_Flo64ToInt128Chk(double a, FiBits128 *value, FiBits1 *valid)
{
        foamc_bits128 out = foamc_make(0, 0);
        foamc_status  status = foamc_float_to_integer_bits(
                foamc_float64_bitcast_bits(a), 64, 128, FOAMC_SIGNED,
                FOAMC_ROUND_ZERO, FOAMC_CONVERT_IEEE, &out);
        if (status == FOAMC_CONVERSION_ERROR) {
                if (valid)
                        *valid = 0;
                if (value)
                        *value = foamc_make(0, 0);
                return;
        }
        foamc_require_conversion_status(status);
        if (valid)
                *valid = 1;
        if (value)
                *value = out;
}
#define FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, K, IW, T, S)                     \
        FOAMC_FLOAT_INT(FNAME##To##K##IW, FT, FW, IW, S, T)                    \
        FOAMC_FLOAT_INT_RND(FNAME##To##K##IW##Rnd, FT, FW, IW, S, T)           \
        FOAMC_FLOAT_INT_SAT(FNAME##To##K##IW##Sat, FT, FW, IW, S, T)
#define FOAMC_DEFINE_FLOAT_DEST(FNAME, FT, FW)                                 \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Int, 16, FiBits16, FOAMC_SIGNED) \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Nat, 16, FiBits16,               \
                               FOAMC_UNSIGNED)                                 \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Int, 32, FiBits32, FOAMC_SIGNED) \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Nat, 32, FiBits32,               \
                               FOAMC_UNSIGNED)                                 \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Int, 64, FiBits64, FOAMC_SIGNED) \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Nat, 64, FiBits64,               \
                               FOAMC_UNSIGNED)                                 \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Int, 128, FiBits128,             \
                               FOAMC_SIGNED)                                   \
        FOAMC_DEFINE_FLOAT_INT(FNAME, FT, FW, Nat, 128, FiBits128,             \
                               FOAMC_UNSIGNED)
FOAMC_DEFINE_FLOAT_DEST(Flo32, float, 32)
FOAMC_DEFINE_FLOAT_DEST(Flo64, double, 64)
#undef FOAMC_DEFINE_FLOAT_DEST
static inline FiBits16
foamc_Flo128ToInt16(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 16, FOAMC_SIGNED, &out));
        return (FiBits16) out.lo;
}
static inline FiBits16
foamc_Flo128ToNat16(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 16, FOAMC_UNSIGNED, &out));
        return (FiBits16) out.lo;
}
static inline FiBits32
foamc_Flo128ToInt32(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 32, FOAMC_SIGNED, &out));
        return (FiBits32) out.lo;
}
static inline FiBits32
foamc_Flo128ToNat32(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 32, FOAMC_UNSIGNED, &out));
        return (FiBits32) out.lo;
}
static inline FiBits64
foamc_Flo128ToInt64(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 64, FOAMC_SIGNED, &out));
        return out.lo;
}
static inline FiBits64
foamc_Flo128ToNat64(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 64, FOAMC_UNSIGNED, &out));
        return out.lo;
}
static inline FiBits128
foamc_Flo128ToInt128(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 128, FOAMC_SIGNED, &out));
        return out;
}
static inline FiBits128
foamc_Flo128ToNat128(FiBits128 a)
{
        foamc_bits128 out;
        foamc_require_conversion_status(
                foamc_float128_to_integer_bits(a, 128, FOAMC_UNSIGNED, &out));
        return out;
}
#undef FOAMC_DEFINE_FLOAT_INT
#undef FOAMC_FLOAT_INT_SAT
#undef FOAMC_FLOAT_INT_RND
#undef FOAMC_FLOAT_INT
#undef FOAMC_FLOAT_INT_BODY
static inline FiBits1
foamc_Char32_Valid(FiBits32 a)
{
        return foamc_char32_valid(a);
}
static inline FiBits1
foamc_Char32_EQ(FiBits32 a, FiBits32 b)
{
        return a == b;
}
static inline FiBits1
foamc_Char32_NE(FiBits32 a, FiBits32 b)
{
        return a != b;
}
static inline FiBits1
foamc_Char32_LT(FiBits32 a, FiBits32 b)
{
        return a < b;
}
static inline FiBits1
foamc_Char32_LE(FiBits32 a, FiBits32 b)
{
        return a <= b;
}
static inline void
foamc_Int32_Div(FiBits32 a, FiBits32 b, FiBits32 *q, FiBits32 *r)
{
        foamc_i32_division d;
        foamc_require_division_status(foamc_i32_div(a, b, FOAMC_SIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits32
foamc_Int32_Quo(FiBits32 a, FiBits32 b)
{
        FiBits32 q, r;
        foamc_Int32_Div(a, b, &q, &r);
        return q;
}
static inline FiBits32
foamc_Int32_Rem(FiBits32 a, FiBits32 b)
{
        FiBits32 q, r;
        foamc_Int32_Div(a, b, &q, &r);
        return r;
}
static inline FiBits32
foamc_Int32_Mod(FiBits32 a, FiBits32 b)
{
        FiBits32 r;
        foamc_require_division_status(foamc_i32_mod(a, b, FOAMC_SIGNED, &r));
        return r;
}
static inline void
foamc_Nat32_Div(FiBits32 a, FiBits32 b, FiBits32 *q, FiBits32 *r)
{
        foamc_i32_division d;
        foamc_require_division_status(foamc_i32_div(a, b, FOAMC_UNSIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits32
foamc_Nat32_Quo(FiBits32 a, FiBits32 b)
{
        FiBits32 q, r;
        foamc_Nat32_Div(a, b, &q, &r);
        return q;
}
static inline FiBits32
foamc_Nat32_Rem(FiBits32 a, FiBits32 b)
{
        FiBits32 q, r;
        foamc_Nat32_Div(a, b, &q, &r);
        return r;
}
static inline FiBits32
foamc_Nat32_Mod(FiBits32 a, FiBits32 b)
{
        FiBits32 r;
        foamc_require_division_status(foamc_i32_mod(a, b, FOAMC_UNSIGNED, &r));
        return r;
}
static inline void
foamc_Int64_Div(FiBits64 a, FiBits64 b, FiBits64 *q, FiBits64 *r)
{
        foamc_i64_division d;
        foamc_require_division_status(foamc_i64_div(a, b, FOAMC_SIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits64
foamc_Int64_Quo(FiBits64 a, FiBits64 b)
{
        FiBits64 q, r;
        foamc_Int64_Div(a, b, &q, &r);
        return q;
}
static inline FiBits64
foamc_Int64_Rem(FiBits64 a, FiBits64 b)
{
        FiBits64 q, r;
        foamc_Int64_Div(a, b, &q, &r);
        return r;
}
static inline FiBits64
foamc_Int64_Mod(FiBits64 a, FiBits64 b)
{
        FiBits64 r;
        foamc_require_division_status(foamc_i64_mod(a, b, FOAMC_SIGNED, &r));
        return r;
}
static inline void
foamc_Nat64_Div(FiBits64 a, FiBits64 b, FiBits64 *q, FiBits64 *r)
{
        foamc_i64_division d;
        foamc_require_division_status(foamc_i64_div(a, b, FOAMC_UNSIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits64
foamc_Nat64_Quo(FiBits64 a, FiBits64 b)
{
        if (b)
                return a / b;
        FiBits64 q, r;
        foamc_Nat64_Div(a, b, &q, &r);
        return q;
}
static inline FiBits64
foamc_Nat64_Rem(FiBits64 a, FiBits64 b)
{
        if (b)
                return a % b;
        FiBits64 q, r;
        foamc_Nat64_Div(a, b, &q, &r);
        return r;
}
static inline FiBits64
foamc_Nat64_Mod(FiBits64 a, FiBits64 b)
{
        FiBits64 r;
        foamc_require_division_status(foamc_i64_mod(a, b, FOAMC_UNSIGNED, &r));
        return r;
}
static inline void
foamc_Int128_Div(FiBits128 a, FiBits128 b, FiBits128 *q, FiBits128 *r)
{
        foamc_div_result d;
        foamc_require_division_status(
                foamc_integer_div(a, b, 128, FOAMC_SIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits128
foamc_Int128_Quo(FiBits128 a, FiBits128 b)
{
        FiBits128 q, r;
        foamc_Int128_Div(a, b, &q, &r);
        return q;
}
static inline FiBits128
foamc_Int128_Rem(FiBits128 a, FiBits128 b)
{
        FiBits128 q, r;
        foamc_Int128_Div(a, b, &q, &r);
        return r;
}
static inline FiBits128
foamc_Int128_Mod(FiBits128 a, FiBits128 b)
{
        FiBits128 r;
        foamc_require_division_status(
                foamc_integer_mod(a, b, 128, FOAMC_SIGNED, &r));
        return r;
}
static inline void
foamc_Nat128_Div(FiBits128 a, FiBits128 b, FiBits128 *q, FiBits128 *r)
{
        foamc_div_result d;
        foamc_require_division_status(
                foamc_integer_div(a, b, 128, FOAMC_UNSIGNED, &d));
        if (q)
                *q = d.quotient;
        if (r)
                *r = d.remainder;
}
static inline FiBits128
foamc_Nat128_Quo(FiBits128 a, FiBits128 b)
{
        FiBits128 q, r;
        foamc_Nat128_Div(a, b, &q, &r);
        return q;
}
static inline FiBits128
foamc_Nat128_Rem(FiBits128 a, FiBits128 b)
{
        FiBits128 q, r;
        foamc_Nat128_Div(a, b, &q, &r);
        return r;
}
static inline FiBits128
foamc_Nat128_Mod(FiBits128 a, FiBits128 b)
{
        FiBits128 r;
        foamc_require_division_status(
                foamc_integer_mod(a, b, 128, FOAMC_UNSIGNED, &r));
        return r;
}
static inline FiBits16
foamc_Bits16_BitcastFlo16(FiBits16 a)
{
        return a;
}
static inline FiBits16
foamc_Flo16_BitcastBits16(FiBits16 a)
{
        return a;
}
static inline float
foamc_Bits32_BitcastFlo32(FiBits32 a)
{
        return foamc_bits32_bitcast_float(a);
}
static inline FiBits32
foamc_Flo32_BitcastBits32(float a)
{
        return foamc_float32_bitcast_bits(a);
}
static inline double
foamc_Bits64_BitcastFlo64(FiBits64 a)
{
        return foamc_bits64_bitcast_float(a);
}
static inline FiBits64
foamc_Flo64_BitcastBits64(double a)
{
        return foamc_float64_bitcast_bits(a);
}
static inline FiBits128
foamc_Bits128_BitcastFlo128(FiBits128 a)
{
        return a;
}
static inline FiBits128
foamc_Flo128_BitcastBits128(FiBits128 a)
{
        return a;
}

/* Hints never change an isolated operation: retain import/export semantics. */
static inline void
foamc_Bits1_AddCarryHint(FiBits1 c, FiBits1 a, FiBits1 b, FiChainHint hint,
                         FiBits1 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits1_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits1_SubBorrowHint(FiBits1 c, FiBits1 a, FiBits1 b, FiChainHint hint,
                          FiBits1 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits1_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits2_AddCarryHint(FiBits1 c, FiBits2 a, FiBits2 b, FiChainHint hint,
                         FiBits2 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits2_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits2_SubBorrowHint(FiBits1 c, FiBits2 a, FiBits2 b, FiChainHint hint,
                          FiBits2 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits2_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits4_AddCarryHint(FiBits1 c, FiBits4 a, FiBits4 b, FiChainHint hint,
                         FiBits4 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits4_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits4_SubBorrowHint(FiBits1 c, FiBits4 a, FiBits4 b, FiChainHint hint,
                          FiBits4 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits4_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits8_AddCarryHint(FiBits1 c, FiBits8 a, FiBits8 b, FiChainHint hint,
                         FiBits8 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits8_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits8_SubBorrowHint(FiBits1 c, FiBits8 a, FiBits8 b, FiChainHint hint,
                          FiBits8 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits8_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits16_AddCarryHint(FiBits1 c, FiBits16 a, FiBits16 b, FiChainHint hint,
                          FiBits16 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits16_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits16_SubBorrowHint(FiBits1 c, FiBits16 a, FiBits16 b, FiChainHint hint,
                           FiBits16 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits16_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits32_AddCarryHint(FiBits1 c, FiBits32 a, FiBits32 b, FiChainHint hint,
                          FiBits32 *lo, FiBits1 *hi)
{
#if FOAMC_NATIVE_CHAIN32
        if (hint != FiChainNone) {
                foamc_chain32_add(c, a, b, lo, hi);
                return;
        }
#else
        (void) hint;
#endif
        foamc_Bits32_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits32_SubBorrowHint(FiBits1 c, FiBits32 a, FiBits32 b, FiChainHint hint,
                           FiBits32 *lo, FiBits1 *hi)
{
#if FOAMC_NATIVE_CHAIN32
        if (hint != FiChainNone) {
                foamc_chain32_sub(c, a, b, lo, hi);
                return;
        }
#else
        (void) hint;
#endif
        foamc_Bits32_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits64_AddCarryHint(FiBits1 c, FiBits64 a, FiBits64 b, FiChainHint hint,
                          FiBits64 *lo, FiBits1 *hi)
{
        (void) hint;
#if FOAMC_NATIVE_CHAIN64
        if (hint != FiChainNone) {
                foamc_chain64_add(c, a, b, lo, hi);
                return;
        }
#endif
        foamc_Bits64_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits64_SubBorrowHint(FiBits1 c, FiBits64 a, FiBits64 b, FiChainHint hint,
                           FiBits64 *lo, FiBits1 *hi)
{
        (void) hint;
#if FOAMC_NATIVE_CHAIN64
        if (hint != FiChainNone) {
                foamc_chain64_sub(c, a, b, lo, hi);
                return;
        }
#endif
        foamc_Bits64_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Bits128_AddCarryHint(FiBits1 c, FiBits128 a, FiBits128 b,
                           FiChainHint hint, FiBits128 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits128_AddCarry(c, a, b, lo, hi);
}
static inline void
foamc_Bits128_SubBorrowHint(FiBits1 c, FiBits128 a, FiBits128 b,
                            FiChainHint hint, FiBits128 *lo, FiBits1 *hi)
{
        (void) hint;
        foamc_Bits128_SubBorrow(c, a, b, lo, hi);
}
static inline void
foamc_Chain64_AddStepHint(FiBits64 cin, FiBits64 a, FiBits64 b,
                          FiChainHint hint, FiBits64 *lo, FiBits64 *cout)
{
        (void) hint;
        foamc_Chain64_AddStep(cin, a, b, lo, cout);
}
static inline void
foamc_Chain64_SubStepHint(FiBits64 bin, FiBits64 a, FiBits64 b,
                          FiChainHint hint, FiBits64 *lo, FiBits64 *bout)
{
        (void) hint;
        foamc_Chain64_SubStep(bin, a, b, lo, bout);
}
static inline void
foamc_Chain64_MulLoHIHint(FiBits64 a, FiBits64 b, FiChainHint hint,
                          FiBits64 *lo, FiBits64 *hi)
{
        (void) hint;
        foamc_Chain64_MulLoHI(a, b, lo, hi);
}
static inline void
foamc_Chain64_MulAddHint(FiBits64 cin, FiBits64 a, FiBits64 b, FiBits64 c,
                         FiChainHint hint, FiBits64 *lo, FiBits64 *hi)
{
#if FOAMC_NATIVE_CHAIN64
        if (hint != FiChainNone) {
                foamc_chain64_muladd(cin, a, b, c, lo, hi);
                return;
        }
#else
        (void) hint;
#endif
        foamc_Chain64_MulAdd(cin, a, b, c, lo, hi);
}
static inline void
foamc_Chain64_MulSubHint(FiBits64 bin, FiBits64 a, FiBits64 b, FiBits64 c,
                         FiChainHint hint, FiBits64 *lo, FiBits64 *bout)
{
        (void) hint;
        foamc_Chain64_MulSub(bin, a, b, c, lo, bout);
}
static inline void
foamc_Chain64_DivStepHint(FiBits64 lo, FiBits64 hi, FiBits64 d,
                          FiChainHint hint, FiBits64 *q, FiBits64 *r)
{
        (void) hint;
        foamc_Chain64_DivStep(lo, hi, d, q, r);
}
static inline void
foamc_Chain64_DivLoHIHint(FiBits64 lo, FiBits64 hi, FiBits64 d,
                          FiChainHint hint, FiBits64 *qlo, FiBits64 *qhi,
                          FiBits64 *r)
{
        (void) hint;
        foamc_Chain64_DivLoHI(lo, hi, d, qlo, qhi, r);
}
static inline void
foamc_Chain64_ShLLoHIHint(FiBits64 lo, FiBits64 hi, FiBits64 n,
                          FiChainHint hint, FiBits64 *lo2, FiBits64 *hi2)
{
        (void) hint;
        foamc_Chain64_ShLLoHI(lo, hi, n, lo2, hi2);
}
static inline void
foamc_Chain64_ShRLoHIHint(FiBits64 lo, FiBits64 hi, FiBits64 n,
                          FiChainHint hint, FiBits64 *lo2, FiBits64 *hi2)
{
        (void) hint;
        foamc_Chain64_ShRLoHI(lo, hi, n, lo2, hi2);
}
static inline void
foamc_Chain64_SarLoHIHint(FiBits64 lo, FiBits64 hi, FiBits64 n,
                          FiChainHint hint, FiBits64 *lo2, FiBits64 *hi2)
{
        (void) hint;
        foamc_Chain64_SarLoHI(lo, hi, n, lo2, hi2);
}
/* Identified operations retain the same isolated mathematical implementation.
 * Literal identities are compile-time information; no cell, lookup or machine
 * state is introduced by this portable one-to-one fallback. Only the shared
 * chain proof may select a composed realization in GenC. Historical Hint entry
 * points and their calling conventions remain untouched. */
static inline void
foamc_Bits1_AddCarryChain(FiBits1 c, FiBits1 a, FiBits1 b, FiBits32 chainId,
                          FiChainPosition position, FiBits1 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits1_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits1_SubBorrowChain(FiBits1 c, FiBits1 a, FiBits1 b, FiBits32 chainId,
                           FiChainPosition position, FiBits1 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits1_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits2_AddCarryChain(FiBits1 c, FiBits2 a, FiBits2 b, FiBits32 chainId,
                          FiChainPosition position, FiBits2 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits2_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits2_SubBorrowChain(FiBits1 c, FiBits2 a, FiBits2 b, FiBits32 chainId,
                           FiChainPosition position, FiBits2 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits2_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits4_AddCarryChain(FiBits1 c, FiBits4 a, FiBits4 b, FiBits32 chainId,
                          FiChainPosition position, FiBits4 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits4_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits4_SubBorrowChain(FiBits1 c, FiBits4 a, FiBits4 b, FiBits32 chainId,
                           FiChainPosition position, FiBits4 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits4_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits8_AddCarryChain(FiBits1 c, FiBits8 a, FiBits8 b, FiBits32 chainId,
                          FiChainPosition position, FiBits8 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits8_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits8_SubBorrowChain(FiBits1 c, FiBits8 a, FiBits8 b, FiBits32 chainId,
                           FiChainPosition position, FiBits8 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits8_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits16_AddCarryChain(FiBits1 c, FiBits16 a, FiBits16 b, FiBits32 chainId,
                           FiChainPosition position, FiBits16 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits16_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits16_SubBorrowChain(FiBits1 c, FiBits16 a, FiBits16 b, FiBits32 chainId,
                            FiChainPosition position, FiBits16 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits16_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits32_AddCarryChain(FiBits1 c, FiBits32 a, FiBits32 b, FiBits32 chainId,
                           FiChainPosition position, FiBits32 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits32_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits32_SubBorrowChain(FiBits1 c, FiBits32 a, FiBits32 b, FiBits32 chainId,
                            FiChainPosition position, FiBits32 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits32_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits64_AddCarryChain(FiBits1 c, FiBits64 a, FiBits64 b, FiBits32 chainId,
                           FiChainPosition position, FiBits64 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits64_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits64_SubBorrowChain(FiBits1 c, FiBits64 a, FiBits64 b, FiBits32 chainId,
                            FiChainPosition position, FiBits64 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits64_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits128_AddCarryChain(FiBits1 c, FiBits128 a, FiBits128 b,
                            FiBits32 chainId, FiChainPosition position,
                            FiBits128 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits128_AddCarryHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Bits128_SubBorrowChain(FiBits1 c, FiBits128 a, FiBits128 b,
                             FiBits32 chainId, FiChainPosition position,
                             FiBits128 *lo, FiBits1 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Bits128_SubBorrowHint(c, a, b, FiChainSingle, lo, hi);
}
static inline void
foamc_Chain64_AddStepChain(FiBits64 cin, FiBits64 a, FiBits64 b,
                           FiBits32 chainId, FiChainPosition position,
                           FiBits64 *lo, FiBits64 *cout)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_AddStepHint(cin, a, b, FiChainSingle, lo, cout);
}
static inline void
foamc_Chain64_SubStepChain(FiBits64 bin, FiBits64 a, FiBits64 b,
                           FiBits32 chainId, FiChainPosition position,
                           FiBits64 *lo, FiBits64 *bout)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_SubStepHint(bin, a, b, FiChainSingle, lo, bout);
}
static inline void
foamc_Chain64_MulAddChain(FiBits64 cin, FiBits64 a, FiBits64 b, FiBits64 c,
                          FiBits32 chainId, FiChainPosition position,
                          FiBits64 *lo, FiBits64 *hi)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_MulAddHint(cin, a, b, c, FiChainSingle, lo, hi);
}
static inline void
foamc_Chain64_MulSubChain(FiBits64 bin, FiBits64 a, FiBits64 b, FiBits64 c,
                          FiBits32 chainId, FiChainPosition position,
                          FiBits64 *lo, FiBits64 *bout)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_MulSubHint(bin, a, b, c, FiChainSingle, lo, bout);
}
static inline void
foamc_Chain64_DivStepChain(FiBits64 lo, FiBits64 hi, FiBits64 d,
                           FiBits32 chainId, FiChainPosition position,
                           FiBits64 *q, FiBits64 *r)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_DivStepHint(lo, hi, d, FiChainSingle, q, r);
}
static inline void
foamc_Chain64_DivLoHIChain(FiBits64 lo, FiBits64 hi, FiBits64 d,
                           FiBits32 chainId, FiChainPosition position,
                           FiBits64 *qlo, FiBits64 *qhi, FiBits64 *r)
{
        (void) chainId;
        (void) position;
        foamc_Chain64_DivLoHIHint(lo, hi, d, FiChainSingle, qlo, qhi, r);
}
#endif /* ALDOR_FOAMC_FOAM_C99_ADAPTER_H */
