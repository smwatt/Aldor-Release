/*****************************************************************************
 *
 * foamc_float.h: IEEE binary32 / binary64 ordinary operations, C99 and
 * C++20.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* IEEE binary32 / binary64 ordinary operations, C99 and C++20.
 * No directed-rounding emulation; the caller owns FP environment policy.
 */
#ifndef ALDOR_FOAMC_FLOAT_INLINE_H
#define ALDOR_FOAMC_FLOAT_INLINE_H
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include "foamc_types.h"
/* These require IEEE interchange binary32/64, as does the existing runtime. */
typedef char foamc_fp_fast_widths[(sizeof(float) == 4 && sizeof(double) == 8)
                                          ? 1
                                          : -1];
#define FOAMC_FLOAT_OPS(W, T, SQRT, FMA, NEXT, COPY, ABS)                      \
        static inline T foamc_f##W##_add(T a, T b)                             \
        {                                                                      \
                return a + b;                                                  \
        }                                                                      \
        static inline T foamc_f##W##_sub(T a, T b)                             \
        {                                                                      \
                return a - b;                                                  \
        }                                                                      \
        static inline T foamc_f##W##_mul(T a, T b)                             \
        {                                                                      \
                return a * b;                                                  \
        }                                                                      \
        static inline T foamc_f##W##_div(T a, T b)                             \
        {                                                                      \
                return a / b;                                                  \
        }                                                                      \
        static inline T foamc_f##W##_neg(T a)                                  \
        {                                                                      \
                return -a;                                                     \
        }                                                                      \
        static inline T foamc_f##W##_abs(T a)                                  \
        {                                                                      \
                return ABS(a);                                                 \
        }                                                                      \
        static inline T foamc_f##W##_sqrt(T a)                                 \
        {                                                                      \
                return SQRT(a);                                                \
        }                                                                      \
        static inline T foamc_f##W##_fma(T a, T b, T c)                        \
        {                                                                      \
                return FMA(a, b, c);                                           \
        }                                                                      \
        static inline T foamc_f##W##_next(T a)                                 \
        {                                                                      \
                return NEXT(a, (T) INFINITY);                                  \
        }                                                                      \
        static inline T foamc_f##W##_prev(T a)                                 \
        {                                                                      \
                return NEXT(a, (T) - INFINITY);                                \
        }                                                                      \
        static inline T foamc_f##W##_copy_sign(T a, T b)                       \
        {                                                                      \
                return COPY(a, b);                                             \
        }                                                                      \
        static inline int foamc_f##W##_iszero(T a)                             \
        {                                                                      \
                return a == (T) 0;                                             \
        }                                                                      \
        static inline int foamc_f##W##_isneg(T a)                              \
        {                                                                      \
                return a < (T) 0;                                              \
        }                                                                      \
        static inline int foamc_f##W##_ispos(T a)                              \
        {                                                                      \
                return a > (T) 0;                                              \
        }                                                                      \
        static inline int foamc_f##W##_isfinite(T a)                           \
        {                                                                      \
                return !!isfinite(a);                                          \
        }                                                                      \
        static inline int foamc_f##W##_isinf(T a)                              \
        {                                                                      \
                return !!isinf(a);                                             \
        }                                                                      \
        static inline int foamc_f##W##_isnan(T a)                              \
        {                                                                      \
                return !!isnan(a);                                             \
        }                                                                      \
        static inline int foamc_f##W##_signbit(T a)                            \
        {                                                                      \
                return !!signbit(a);                                           \
        }                                                                      \
        static inline int foamc_f##W##_cmp(T a, T b, int *unordered)           \
        {                                                                      \
                if (unordered) {                                               \
                        *unordered = !!isnan(a) || !!isnan(b);                 \
                }                                                              \
                return (a > b) ? 1 : ((a < b) ? -1 : 0);                       \
        }
FOAMC_FLOAT_OPS(32, float, sqrtf, fmaf, nextafterf, copysignf, fabsf)
#if defined(__CYGWIN__) && defined(__x86_64__)
#include <stdio.h>
#include <stdlib.h>
/* Keep Win32 types and macros out of generated C.  These private names
 * use the x86-64 Cygwin ABI for the three kernel32 loader entry points.
 */
extern void *foamc_load_library(const char *, void *, uint32_t)
        __asm__("LoadLibraryExA");
extern void (*foamc_get_proc(void *, const char *))(void)
        __asm__("GetProcAddress");
extern int foamc_free_library(void *)
        __asm__("FreeLibrary");

/* Cygwin libm can round the product before adding.  Keep the FMA
 * instruction in a separate function for machines that support it.
 */
static inline double __attribute__((target("fma")))
foamc_f64_fma_native(double a, double b, double c)
{
#if defined(__clang__)
        return __builtin_elementwise_fma(a, b, c);
#else
        return __builtin_fma(a, b, c);
#endif
}

/* Use the system UCRT's fused operation without changing its CPU policy.
 * Each translation unit retains one reference while its pointer is live.
 */
static inline double
foamc_f64_fma_ucrt(double a, double b, double c)
{
        typedef double (*Fma)(double, double, double);
        /* A fork child must load its own DLL before using the address. */
        static Fma cached __attribute__((section(".data_cygwin_nocopy")));
        Fma fn = __atomic_load_n(&cached, __ATOMIC_ACQUIRE);

        if (!fn) {
                const uint32_t search_system32 = 0x00000800;
                void *module = foamc_load_library("ucrtbase.dll", NULL,
                                                  search_system32);
                void (*address)(void) = module
                                      ? foamc_get_proc(module, "fma") : NULL;
                Fma expected = NULL;

                if (!address) {
                        fputs("FOAM requires system ucrtbase.dll!fma on this CPU\n",
                              stderr);
                        abort();
                }
                memcpy(&fn, &address, sizeof(fn));
                if (!__atomic_compare_exchange_n(&cached, &expected, fn, 0,
                                                 __ATOMIC_ACQ_REL,
                                                 __ATOMIC_ACQUIRE)) {
                        foamc_free_library(module);
                        fn = expected;
                }
        }
        return fn(a, b, c);
}

static inline double
foamc_f64_fma_cygwin(double a, double b, double c)
{
#ifndef FOAMC_TEST_FORCE_FMA_FALLBACK
        if (__builtin_cpu_supports("fma"))
                return foamc_f64_fma_native(a, b, c);
#endif
        return foamc_f64_fma_ucrt(a, b, c);
}

FOAMC_FLOAT_OPS(64, double, sqrt, foamc_f64_fma_cygwin, nextafter, copysign, fabs)
#else
FOAMC_FLOAT_OPS(64, double, sqrt, fma, nextafter, copysign, fabs)
#endif
#undef FOAMC_FLOAT_OPS
/* Bit-preserving, non-aliasing representation conversions. */
static inline uint32_t
foamc_f32_bits(float a)
{
        uint32_t v;
        memcpy(&v, &a, 4);
        return v;
}
static inline uint64_t
foamc_f64_bits(double a)
{
        uint64_t v;
        memcpy(&v, &a, 8);
        return v;
}
static inline float
foamc_f32_from_bits(uint32_t a)
{
        float v;
        memcpy(&v, &a, 4);
        return v;
}
static inline double
foamc_f64_from_bits(uint64_t a)
{
        double v;
        memcpy(&v, &a, 8);
        return v;
}
static inline int
foamc_f32_classify_bits(uint32_t a)
{
        uint32_t e = (a >> 23) & UINT32_C(0xff), f = a & UINT32_C(0x7fffff);
        if (e == 0)
                return f ? FOAMC_FLOAT_CLASS_SUBNORMAL : FOAMC_FLOAT_CLASS_ZERO;
        if (e != UINT32_C(0xff))
                return FOAMC_FLOAT_CLASS_NORMAL;
        return f ? FOAMC_FLOAT_CLASS_NAN : FOAMC_FLOAT_CLASS_INFINITY;
}
static inline int
foamc_f64_classify_bits(uint64_t a)
{
        uint64_t e = (a >> 52) & UINT64_C(0x7ff),
                 f = a & UINT64_C(0xfffffffffffff);
        if (e == 0)
                return f ? FOAMC_FLOAT_CLASS_SUBNORMAL : FOAMC_FLOAT_CLASS_ZERO;
        if (e != UINT64_C(0x7ff))
                return FOAMC_FLOAT_CLASS_NORMAL;
        return f ? FOAMC_FLOAT_CLASS_NAN : FOAMC_FLOAT_CLASS_INFINITY;
}
static inline uint32_t
foamc_f32_minmax_bits(uint32_t a, uint32_t b, int maximum)
{
        int ca = foamc_f32_classify_bits(a), cb = foamc_f32_classify_bits(b);
        uint32_t az = a & UINT32_C(0x7fffffff), bz = b & UINT32_C(0x7fffffff);
        uint32_t ka, kb;
        if (ca == FOAMC_FLOAT_CLASS_NAN)
                return cb == FOAMC_FLOAT_CLASS_NAN ? UINT32_C(0x7fc00000) : b;
        if (cb == FOAMC_FLOAT_CLASS_NAN)
                return a;
        if (az == 0 && bz == 0)
                return maximum ? ((a & b) & UINT32_C(0x80000000))
                               : ((a | b) & UINT32_C(0x80000000));
        ka = (a & UINT32_C(0x80000000)) ? ~a : (a ^ UINT32_C(0x80000000));
        kb = (b & UINT32_C(0x80000000)) ? ~b : (b ^ UINT32_C(0x80000000));
        return (maximum ? (ka >= kb) : (ka <= kb)) ? a : b;
}
static inline uint64_t
foamc_f64_minmax_bits(uint64_t a, uint64_t b, int maximum)
{
        int ca = foamc_f64_classify_bits(a), cb = foamc_f64_classify_bits(b);
        uint64_t az = a & UINT64_C(0x7fffffffffffffff),
                 bz = b & UINT64_C(0x7fffffffffffffff);
        uint64_t ka, kb;
        if (ca == FOAMC_FLOAT_CLASS_NAN)
                return cb == FOAMC_FLOAT_CLASS_NAN
                               ? UINT64_C(0x7ff8000000000000)
                               : b;
        if (cb == FOAMC_FLOAT_CLASS_NAN)
                return a;
        if (az == 0 && bz == 0)
                return maximum ? ((a & b) & UINT64_C(0x8000000000000000))
                               : ((a | b) & UINT64_C(0x8000000000000000));
        ka = (a & UINT64_C(0x8000000000000000))
                     ? ~a
                     : (a ^ UINT64_C(0x8000000000000000));
        kb = (b & UINT64_C(0x8000000000000000))
                     ? ~b
                     : (b ^ UINT64_C(0x8000000000000000));
        return (maximum ? (ka >= kb) : (ka <= kb)) ? a : b;
}
static inline float
foamc_f32_min(float a, float b)
{
        return foamc_f32_from_bits(
                foamc_f32_minmax_bits(foamc_f32_bits(a), foamc_f32_bits(b), 0));
}
static inline float
foamc_f32_max(float a, float b)
{
        return foamc_f32_from_bits(
                foamc_f32_minmax_bits(foamc_f32_bits(a), foamc_f32_bits(b), 1));
}
static inline double
foamc_f64_min(double a, double b)
{
        return foamc_f64_from_bits(
                foamc_f64_minmax_bits(foamc_f64_bits(a), foamc_f64_bits(b), 0));
}
static inline double
foamc_f64_max(double a, double b)
{
        return foamc_f64_from_bits(
                foamc_f64_minmax_bits(foamc_f64_bits(a), foamc_f64_bits(b), 1));
}
#endif
