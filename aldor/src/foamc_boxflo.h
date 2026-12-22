/*****************************************************************************
 *
 * foamc_boxflo.h: BoxFlo numerical operations, C99 and C++20.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* BoxFlo numerical operations, C99 and C++20.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 * Caller-mode binary64 operations followed by flag-free nearest-even reduction.
 * Generated clients must preserve the ordinary floating association contract;
 * the existing NonAssoc C-emission policy supplies that contract. */
#ifndef ALDOR_FOAMC_BOXFLO_H
#define ALDOR_FOAMC_BOXFLO_H
#include "platform.h"
#include "foamc_float.h"
/* Compiler IR already uses FoamBox for an AST-node pointer. Standalone value
 * clients retain the historical alias supplied by foam_box.h. */
#if defined(_FOAM_H_) && !defined(FOAM_BOX_NO_LEGACY_TYPE_ALIAS)
#define FOAM_BOX_NO_LEGACY_TYPE_ALIAS
#define FOAMC_BOXFLO_RESTORE_ALIAS_GUARD
#endif
#include "foam_box.h"
#ifdef FOAMC_BOXFLO_RESTORE_ALIAS_GUARD
#undef FOAMC_BOXFLO_RESTORE_ALIAS_GUARD
#undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
#endif

static inline double
foamc_boxflo_from_f64(double value)
{
        return foamc_f64_from_bits(
                foamBoxFloNormalizeBits(foamc_f64_bits(value)));
}
/* These operations observe the caller's hardware rounding mode and sticky
 * exception flags, even when the result is discarded. Ordinary inline C
 * arithmetic permits constant folding and dead-result removal without those
 * effects; -frounding-math alone does not retain a discarded operation.
 * Volatile native instructions express the effect without changing global
 * compiler flags or saving/restoring the environment around every operation.
 * The memory clobber orders them with caller fenv accesses. It also limits
 * motion/vectorization, so instruction count alone is not a speed guarantee.
 * Other targets use volatile operands/results; their fenv behavior requires
 * target qualification before a public BoxFlo arithmetic export. */
#if (defined(CC_GCC) || defined(CC_CLANG)) && defined(HW_ARM64)
#define FOAMC_BOXFLO_BINARY(NAME, OP, X86, ARM)                                \
        static inline double foamc_boxflo_##NAME(double a, double b)           \
        {                                                                      \
                double value;                                                  \
                __asm__ __volatile__(ARM " %d0, %d1, %d2"                      \
                                     : "=w"(value)                             \
                                     : "w"(a), "w"(b)                          \
                                     : "memory");                              \
                return foamc_boxflo_from_f64(value);                           \
        }
#elif (defined(CC_GCC) || defined(CC_CLANG)) && defined(HW_X86_64)
#define FOAMC_BOXFLO_BINARY(NAME, OP, X86, ARM)                                \
        static inline double foamc_boxflo_##NAME(double a, double b)           \
        {                                                                      \
                __asm__ __volatile__(X86 " %1, %0"                             \
                                     : "+x"(a)                                 \
                                     : "x"(b)                                  \
                                     : "memory");                              \
                return foamc_boxflo_from_f64(a);                               \
        }
#else
#define FOAMC_BOXFLO_BINARY(NAME, OP, X86, ARM)                                \
        static inline double foamc_boxflo_##NAME(double a, double b)           \
        {                                                                      \
                volatile double left = a, right = b;                           \
                volatile double value = left OP right;                         \
                return foamc_boxflo_from_f64(value);                           \
        }
#endif
FOAMC_BOXFLO_BINARY(add, +, "addsd", "fadd")
FOAMC_BOXFLO_BINARY(sub, -, "subsd", "fsub")
FOAMC_BOXFLO_BINARY(mul, *, "mulsd", "fmul")
FOAMC_BOXFLO_BINARY(div, /, "divsd", "fdiv")
#undef FOAMC_BOXFLO_BINARY
static inline double
foamc_boxflo_neg(double a)
{
        return foamc_boxflo_from_f64(foamc_f64_neg(a));
}
static inline double
foamc_boxflo_abs(double a)
{
        return foamc_boxflo_from_f64(foamc_f64_abs(a));
}
static inline int64_t
foamc_boxflo_sgn(double a)
{
        return foamc_f64_signbit(a) ? -INT64_C(1) : INT64_C(1);
}
#endif
