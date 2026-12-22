/* Caller-controlled binary64 environment, then flag-free BoxFlo reduction.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#include <fenv.h>
#include <inttypes.h>
#include <stdio.h>
#include "foamc_boxflo.h"

static unsigned checks;
#define CHECK(c) do { ++checks; if (!(c)) { \
        fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); return 1; \
} } while (0)

static int flags(unsigned mask)
{
        return ((mask & 1) ? FE_INVALID : 0) |
               ((mask & 2) ? FE_DIVBYZERO : 0) |
               ((mask & 4) ? FE_OVERFLOW : 0) |
               ((mask & 8) ? FE_UNDERFLOW : 0) |
               ((mask & 16) ? FE_INEXACT : 0);
}

/* Literal calls also catch compile-time folding in the surrounding C compiler.
 * Every literal operand is admissible at both supported BoxFlo precisions. */
static double operation(unsigned op, double a, double b)
{
        switch (op) {
        case 0: return foamc_boxflo_from_f64(a);
        case 1: return foamc_boxflo_add(a, b);
        case 2: return foamc_boxflo_sub(a, b);
        case 3: return foamc_boxflo_mul(a, b);
        case 4: return foamc_boxflo_div(a, b);
        case 11: return foamc_boxflo_add(1.0, 0x1.1p-50);
        case 12: return foamc_boxflo_sub(1.0, 0x1.1p-50);
        case 13: return foamc_boxflo_mul(0x1.0000000000008p+0, 0x1.0000000000008p+0);
        case 14: return foamc_boxflo_div(1.0, 3.0);
        default: return 0.0;
        }
}

static void discarded(unsigned op, double a, double b)
{
        switch (op) {
        case 0: (void) foamc_boxflo_from_f64(a); break;
        case 1: (void) foamc_boxflo_add(a, b); break;
        case 2: (void) foamc_boxflo_sub(a, b); break;
        case 3: (void) foamc_boxflo_mul(a, b); break;
        case 4: (void) foamc_boxflo_div(a, b); break;
        case 11: (void) foamc_boxflo_add(1.0, 0x1.1p-50); break;
        case 12: (void) foamc_boxflo_sub(1.0, 0x1.1p-50); break;
        case 13: (void) foamc_boxflo_mul(0x1.0000000000008p+0, 0x1.0000000000008p+0); break;
        case 14: (void) foamc_boxflo_div(1.0, 3.0); break;
        }
}

int main(void)
{
        static const int modes[] = {FE_TONEAREST, FE_UPWARD, FE_DOWNWARD, FE_TOWARDZERO};
        unsigned mode, op, mask, rows = 0;
        uint64_t x, y, expected;
        int original = fegetround();
        while (scanf("%u %u %" SCNx64 " %" SCNx64 " %" SCNx64 " %u",
                     &mode, &op, &x, &y, &expected, &mask) == 6) {
                uint64_t bits;
                int observed, required = flags(mask);
#ifdef FE_DENORMALOPERAND
                /* Intel macOS includes denormal operands in FE_ALL_EXCEPT.
                 * Construction uses the integer codec. NaN propagation and
                 * division by zero take precedence over the operand flag. */
                uint64_t ax = x & UINT64_C(0x7fffffffffffffff);
                uint64_t ay = y & UINT64_C(0x7fffffffffffffff);
                const uint64_t normal = UINT64_C(0x0010000000000000);
                const uint64_t infinity = UINT64_C(0x7ff0000000000000);

                if (op && ax <= infinity && ay <= infinity &&
                    !(required & FE_DIVBYZERO) &&
                    ((ax && ax < normal) || (ay && ay < normal)))
                        required |= FE_DENORMALOPERAND;
#endif
                double a = foamc_f64_from_bits(x), b = foamc_f64_from_bits(y);
                ++rows;
                CHECK(mode < 4 && (op <= 4 || (op >= 11 && op <= 14)));
                CHECK(fesetround(modes[mode]) == 0);
                CHECK(feclearexcept(FE_ALL_EXCEPT) == 0);
                CHECK(feraiseexcept(FE_DIVBYZERO) == 0);
                bits = foamc_f64_bits(operation(op, a, b));
                observed = fetestexcept(FE_ALL_EXCEPT);
                if (bits != expected || observed != (required | FE_DIVBYZERO))
                        fprintf(stderr, "row=%u mode=%u op=%u x=%016" PRIx64
                                " y=%016" PRIx64 " got=%016" PRIx64
                                " expected=%016" PRIx64 " flags=%d expected=%d\n",
                                rows, mode, op, x, y, bits, expected, observed,
                                required | FE_DIVBYZERO);
                CHECK(bits == expected);
                CHECK(observed == (required | FE_DIVBYZERO));
                CHECK(fegetround() == modes[mode]);
                CHECK(feclearexcept(FE_ALL_EXCEPT) == 0);
                discarded(op, a, b);
                CHECK(fetestexcept(FE_ALL_EXCEPT) == required);
                CHECK(fegetround() == modes[mode]);
        }
        CHECK(feof(stdin) && rows != 0);
        CHECK(fesetround(original) == 0);
        printf("REP1 BoxFlo environment PASS=%u FAIL=0 SKIP=0\n", checks);
        return 0;
}
