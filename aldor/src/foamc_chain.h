/*****************************************************************************
 *
 * foamc_chain.h: Transparent chain hints and shared native arithmetic
 * fragments.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/* Transparent chain hints and shared native arithmetic fragments.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
 *
 * These are optimization requests, never assertions about implicit machine
 * state. An isolated operation always imports and exports its ordinary value,
 * whatever hint it receives. Only compiler-proved connected operations may
 * omit intermediate transfers, and a flag-dependent sequence must occupy ONE
 * extended asm statement. No dependency is carried across separate statements.
 * The same instruction fragments serve isolated and composed implementations.
 */
#ifndef ALDOR_FOAMC_CHAIN_H
#define ALDOR_FOAMC_CHAIN_H
#include "foamc_types.h"
#include "platform.h"
enum FiChainHintCode {
        FiChainSingle = 0,
        FiChainNone = FiChainSingle,
        FiChainFirst = 1,
        FiChainMiddle = 2,
        FiChainLast = 3
};
typedef FiBits2 FiChainHint;
typedef FiBits2 FiChainPosition;

/* Backend-local division state. This is neither a FOAM type nor an Aldor value
 * or callable ABI. All fields are unmanaged scalar data. GenC proves divisor
 * and previous-remainder applicability independently; hints alone prove neither.
 * Native compilers can retain the fields in registers or eliminate them. Other
 * architectures may choose a different realization or ignore caching entirely. */
typedef struct {
        FiBits64 normalized, inverse, remainder;
        unsigned shift;
} foamc_division_state64;
enum { FOAMC_AUX_DIVISOR = 1, FOAMC_AUX_REMAINDER = 2 };
static inline foamc_division_state64
foamc_division_empty64(void)
{
        foamc_division_state64 s = {0, 0, 0, 0};
        return s;
}

/* A target branch is a realization of an existing typed FOAM comparison and
 * control-flow edge, never a hidden flag passed between asm statements. The
 * two register inputs precede label operand2; CMP and B.HS stay together.
 * This preserves an explicitly selected out-of-line conditional reduction
 * without materializing a Boolean. No outputs or memory effects are hidden.
 * asm goto's control-flow effect is intentional (and implicitly volatile in
 * GNU C); it is not an empty scheduling barrier or a substitute for constraints. */
#if !defined(FOAMC_PORTABLE_CHAIN) && defined(HW_ARM64) && CC_HAS_ASM_GOTO
#define FOAMC_NATIVE_REDUCTION_BRANCH 1
#define FOAMC_REDUCTION_BRANCH32 "cmp %w[a], %w[b]\n\tb.hs %l2\n\t"
#define FOAMC_REDUCTION_BRANCH64 "cmp %x[a], %x[b]\n\tb.hs %l2\n\t"
/* Conditional local corrections share one GT comparison. Reverse its operands
 * so LO is exactly a>b and C is its negation. Nonflag ADD/SUB and CSEL preserve
 * C; SBC with zero therefore subtracts precisely the conditional unit. This is
 * a full-width modular counter adjustment, not a claim that the counter is a
 * single-bit carry. W/X spellings are selected by mathematical operand width. */
#define FOAMC_COMPARE32_GT(a, b) "cmp %w[" b "], %w[" a "]\n\t"
#define FOAMC_COMPARE64_GT(a, b) "cmp %x[" b "], %x[" a "]\n\t"
#define FOAMC_ARITH32_ADD(t, a, b) "add %w[" t "], %w[" a "], %w[" b "]\n\t"
#define FOAMC_ARITH64_ADD(t, a, b) "add %x[" t "], %x[" a "], %x[" b "]\n\t"
#define FOAMC_ARITH32_SUB(t, a, b) "sub %w[" t "], %w[" a "], %w[" b "]\n\t"
#define FOAMC_ARITH64_SUB(t, a, b) "sub %x[" t "], %x[" a "], %x[" b "]\n\t"
#define FOAMC_SELECT32_GT(r, t, f)                                             \
        "csel %w[" r "], %w[" t "], %w[" f "], lo\n\t"
#define FOAMC_SELECT64_GT(r, t, f)                                             \
        "csel %x[" r "], %x[" t "], %x[" f "], lo\n\t"
#define FOAMC_INCREMENT32_GT(r) "cinc %w[" r "], %w[" r "], lo\n\t"
#define FOAMC_INCREMENT64_GT(r) "cinc %x[" r "], %x[" r "], lo\n\t"
#define FOAMC_DECREMENT32_GT(r) "sbc %w[" r "], %w[" r "], wzr\n\t"
#define FOAMC_DECREMENT64_GT(r) "sbc %x[" r "], %x[" r "], xzr\n\t"
#else
#define FOAMC_NATIVE_REDUCTION_BRANCH 0
#endif

/* One operation implementation has three composable parts: import ordinary
 * state, compute, export ordinary state. GenC may omit intermediate imports
 * and exports only after proving value flow. All fragments of a native chain
 * occur in ONE asm, whose cc clobber describes its complete flag dependency.
 *
 * Results use tied, early-clobber operands: an early result must not overwrite
 * a later input. Inputs and outputs are registers; C loads/stores stay visible
 * to the native compiler. No volatile qualifier or memory clobber is needed.
 * AArch64 C is carry for addition and NOT borrow for subtraction. Import and
 * export account for that inversion, while the mathematical interface keeps
 * the same Bits1 convention on all targets.
 *
 * Defining FOAMC_PORTABLE_CHAIN forces the existing ordinary C implementation.
 * Other targets, including RISC-V, continue using explicit value arithmetic.
 */
#if !defined(FOAMC_PORTABLE_CHAIN) &&                                          \
        (defined(CC_GCC) || defined(CC_CLANG)) && defined(HW_ARM64)
#define FOAMC_NATIVE_CHAIN64 1
#define FOAMC_NATIVE_CHAIN32 1
#define FOAMC_CHAIN64_IMPORT_ADD(c) "cmp %x[" c "], #1\n\t"
#define FOAMC_CHAIN64_IMPORT_SUB(c) "cmp xzr, %x[" c "]\n\t"
#define FOAMC_CHAIN64_ADD(r, b) "adcs %x[" r "], %x[" r "], %x[" b "]\n\t"
#define FOAMC_CHAIN64_SUB(r, b) "sbcs %x[" r "], %x[" r "], %x[" b "]\n\t"
#define FOAMC_CHAIN64_EXPORT_ADD(c) "cset %w[" c "], cs\n\t"
#define FOAMC_CHAIN64_EXPORT_SUB(c) "cset %w[" c "], cc\n\t"
#define FOAMC_CHAIN64_RESULT "+&r"
#define FOAMC_CHAIN64_INPUT "r"
#define FOAMC_CHAIN64_CARRY "=r"
/* Arithmetic32 uses W registers; addresses/counters still use X. A native
 * carry flag describes32-bit arithmetic exactly, unlike the smaller Bits<N>
 * carriers. Pair strides derive from the payload width, never pointer size. */
#define FOAMC_CHAIN32_IMPORT_ADD(c) "cmp %w[" c "], #1\n\t"
#define FOAMC_CHAIN32_IMPORT_SUB(c) "cmp wzr, %w[" c "]\n\t"
#define FOAMC_CHAIN32_ADD(r, b) "adcs %w[" r "], %w[" r "], %w[" b "]\n\t"
#define FOAMC_CHAIN32_SUB(r, b) "sbcs %w[" r "], %w[" r "], %w[" b "]\n\t"
#define FOAMC_CHAIN32_EXPORT_ADD(c) FOAMC_CHAIN64_EXPORT_ADD(c)
#define FOAMC_CHAIN32_EXPORT_SUB(c) FOAMC_CHAIN64_EXPORT_SUB(c)
#define FOAMC_CHAIN32_RESULT FOAMC_CHAIN64_RESULT
#define FOAMC_CHAIN32_INPUT FOAMC_CHAIN64_INPUT
#define FOAMC_CHAIN32_CARRY FOAMC_CHAIN64_CARRY
#define FOAMC_CHAIN32_SCRATCH FOAMC_CHAIN64_SCRATCH
#define FOAMC_CHAIN32_MEMORY_WRITE FOAMC_CHAIN64_MEMORY_WRITE
#define FOAMC_CHAIN32_MEMORY_READ FOAMC_CHAIN64_MEMORY_READ
#define FOAMC_CHAIN32_LOAD_PAIR(a, b, p)                                       \
        "ldp %w[" a "], %w[" b "], [%x[" p "]], #8\n\t"
#define FOAMC_CHAIN32_STORE_PAIR(a, b, p)                                      \
        "stp %w[" a "], %w[" b "], [%x[" p "]], #8\n\t"
#define FOAMC_CHAIN32_LOOP_BEGIN FOAMC_CHAIN64_LOOP_BEGIN
#define FOAMC_CHAIN32_LOOP_END(n) FOAMC_CHAIN64_LOOP_END(n)
#define FOAMC_CHAIN32_RANGE(p, n) FOAMC_CHAIN64_RANGE(p, n)
/* Isolated/straight-line composition keeps full-word state in an ordinary
 * register, not just the processor carry flag. The whole-loop zero-addend
 * realization described below instead retains both high-word and flag pieces.
 * Compute independent products first, then add a and cin in dependency order.
 * Each adds/adc pair is internal to the same asm. (B-1)^2+2(B-1)=B^2-1
 * proves that the accumulated high word cannot overflow. The low word is tied
 * to its multiplicand, saving a separate input register; umulh must precede mul
 * because the latter overwrites that input. Early clobbers protect every later
 * operand, including inputs to other products in a composed statement.
 */
#define FOAMC_CHAIN64_PRODUCT_LOW(lo, a, b)                                    \
        "mul %x[" lo "], %x[" a "], %x[" b "]\n\t"
#define FOAMC_CHAIN64_PRODUCT_HIGH(hi, a, b)                                   \
        "umulh %x[" hi "], %x[" a "], %x[" b "]\n\t"
#define FOAMC_CHAIN64_PRODUCT(lo, hi, b)                                       \
        FOAMC_CHAIN64_PRODUCT_HIGH(hi, b, lo)                                  \
        FOAMC_CHAIN64_PRODUCT_LOW(lo, b, lo)
#define FOAMC_CHAIN64_EXPORT_WORD(hi) "adc %x[" hi "], %x[" hi "], xzr\n\t"
#define FOAMC_CHAIN64_START_ADD(r, a) "adds %x[" r "], %x[" r "], %x[" a "]\n\t"
#define FOAMC_CHAIN64_ACCUMULATE(lo, hi, a)                                    \
        FOAMC_CHAIN64_START_ADD(lo, a)                                         \
        FOAMC_CHAIN64_EXPORT_WORD(hi)
/* For zero-addend MulAdd chains the full-word state is (previous product high,
 * processor overflow). Import cin as that high register with a zero flag; each
 * ADCS adds both pieces to the next low product. MUL/UMULH preserve the flag.
 * Since product.hi<=B-2, the final high+flag export is exact, with no narrowing
 * of the full-width mathematical carry. Pair staging reuses the previous-high
 * register only AFTER its old value has been consumed. */
#define FOAMC_CHAIN64_IMPORT_PRODUCT "adds xzr, xzr, xzr\n\t"
#define FOAMC_CHAIN64_HIGH "=&r"
#define FOAMC_CHAIN64_SCRATCH "=&r"
#define FOAMC_CHAIN64_MEMORY_WRITE "=m"
#define FOAMC_CHAIN64_MEMORY_READ "m"
/* Counted-loop composition uses the same arithmetic fragments. Paired accesses
 * require a separately proved contiguous 64-bit layout and pointwise memory
 * independence. SUB (without S) and CBNZ preserve the live carry flag. Numeric
 * label 1 is local to the single asm; no flag dependency crosses statements.
 * RANGE describes all memory effects to the C compiler, without volatile asm
 * or a blanket memory clobber. Its byte extent is proved before composition.
 */
#define FOAMC_CHAIN64_LOAD_PAIR(a, b, p)                                       \
        "ldp %x[" a "], %x[" b "], [%x[" p "]], #16\n\t"
#define FOAMC_CHAIN64_STORE_PAIR(a, b, p)                                      \
        "stp %x[" a "], %x[" b "], [%x[" p "]], #16\n\t"
#define FOAMC_CHAIN64_LOOP_BEGIN "1:\n\t"
#define FOAMC_CHAIN64_LOOP_END(n)                                              \
        "sub %x[" n "], %x[" n "], #1\n\t"                                     \
        "cbnz %x[" n "], 1b\n\t"
#define FOAMC_CHAIN64_RANGE(p, n) (*(unsigned char (*)[(n)])(p))
#else
#define FOAMC_NATIVE_CHAIN64 0
#define FOAMC_NATIVE_CHAIN32 0
#endif

#if FOAMC_NATIVE_CHAIN64 && FOAMC_NATIVE_REDUCTION_BRANCH
/* One exact normalized quotient step. All flag dependencies, including the
 * uncommon final correction, are inside ONE asm; no memory or implicit state
 * crosses its boundary. Early-clobber outputs protect every remaining input.
 * The comparison/selection fragments are the same general correction machinery
 * used for ordinary scalar diamonds. Numeric label1 is local to this asm. */
#define FOAMC_CHAIN64_DIV_NORMALIZED                                                        \
        "add %x[q], %x[hi], #1\n\t" FOAMC_CHAIN64_PRODUCT_LOW("pl", "hi", "v")              \
                FOAMC_CHAIN64_PRODUCT_HIGH(                                                 \
                        "tmp", "hi",                                                        \
                        "v") "adds %x[pl], %x[pl], %x[lo]\n\t"                              \
                             "adc %x[q], %x[q], %x[tmp]\n\t"                                \
                             "msub %x[r], %x[q], %x[d], %x[lo]\n\t" FOAMC_COMPARE64_GT(     \
                                     "r", "pl") FOAMC_ARITH64_ADD("tmp", "r",               \
                                                                  "d")                      \
                                     FOAMC_SELECT64_GT("r", "tmp", "r")                     \
                                             FOAMC_DECREMENT64_GT(                          \
                                                     "q") "cmp %x[r], %x[d]\n\tb.lo 1f\n\t" \
                                                          "add %x[q], %x[q], #1\n\tsub %x[r], %x[r], %x[d]\n\t1:\n\t"
#endif

#if FOAMC_NATIVE_CHAIN64
/* The isolated builtin uses exactly the fragments used by GenC composition.
 * A hint alone cannot establish an incoming processor flag: even Middle and
 * Last import/export here. Only a validated composed C statement removes them.
 */
#define FOAMC_DEFINE_FLAG_CHAIN(W, T)                                          \
        static inline void foamc_chain##W##_add(FiBits1 cin, T a, T b, T *lo,  \
                                                FiBits1 *cout)                 \
        {                                                                      \
                T       c = (T) (cin & 1u);                                    \
                FiBits1 out;                                                   \
                __asm__(FOAMC_CHAIN##W##_IMPORT_ADD("ci")                      \
                                FOAMC_CHAIN##W##_ADD("r", "b")                 \
                                        FOAMC_CHAIN##W##_EXPORT_ADD("co")      \
                        : [r] FOAMC_CHAIN##W##_RESULT(a),                      \
                          [co] FOAMC_CHAIN##W##_CARRY(out)                     \
                        : [ci] "r"(c), [b] FOAMC_CHAIN##W##_INPUT(b)           \
                        : "cc");                                               \
                if (lo) {                                                      \
                        *lo = a;                                               \
                }                                                              \
                if (cout) {                                                    \
                        *cout = out;                                           \
                }                                                              \
        }                                                                      \
        static inline void foamc_chain##W##_sub(FiBits1 bin, T a, T b, T *lo,  \
                                                FiBits1 *bout)                 \
        {                                                                      \
                T       c = (T) (bin & 1u);                                    \
                FiBits1 out;                                                   \
                __asm__(FOAMC_CHAIN##W##_IMPORT_SUB("ci")                      \
                                FOAMC_CHAIN##W##_SUB("r", "b")                 \
                                        FOAMC_CHAIN##W##_EXPORT_SUB("co")      \
                        : [r] FOAMC_CHAIN##W##_RESULT(a),                      \
                          [co] FOAMC_CHAIN##W##_CARRY(out)                     \
                        : [ci] "r"(c), [b] FOAMC_CHAIN##W##_INPUT(b)           \
                        : "cc");                                               \
                if (lo) {                                                      \
                        *lo = a;                                               \
                }                                                              \
                if (bout) {                                                    \
                        *bout = out;                                           \
                }                                                              \
        }
FOAMC_DEFINE_FLAG_CHAIN(32, FiBits32)
FOAMC_DEFINE_FLAG_CHAIN(64, FiBits64)
#undef FOAMC_DEFINE_FLAG_CHAIN
static inline void
foamc_chain64_muladd(FiBits64 cin, FiBits64 a, FiBits64 b, FiBits64 c,
                     FiBits64 *lo, FiBits64 *hi)
{
        FiBits64 high;
        if (a == 0) {
                __asm__(FOAMC_CHAIN64_PRODUCT("lo", "hi", "b")
                                FOAMC_CHAIN64_ACCUMULATE("lo", "hi", "ci")
                        : [lo] FOAMC_CHAIN64_RESULT(c), [hi] FOAMC_CHAIN64_HIGH(
                                                                high)
                        : [b] FOAMC_CHAIN64_INPUT(b), [ci] FOAMC_CHAIN64_INPUT(
                                                              cin)
                        : "cc");
        }
        else {
                __asm__(FOAMC_CHAIN64_PRODUCT("lo", "hi", "b")
                                FOAMC_CHAIN64_ACCUMULATE("lo", "hi", "a")
                                        FOAMC_CHAIN64_ACCUMULATE("lo", "hi",
                                                                 "ci")
                        : [lo] FOAMC_CHAIN64_RESULT(c), [hi] FOAMC_CHAIN64_HIGH(
                                                                high)
                        :
                        [a] FOAMC_CHAIN64_INPUT(a), [b] FOAMC_CHAIN64_INPUT(b),
                        [ci] FOAMC_CHAIN64_INPUT(cin)
                        : "cc");
        }
        if (lo)
                *lo = c;
        if (hi)
                *hi = high;
}
#endif
#endif
