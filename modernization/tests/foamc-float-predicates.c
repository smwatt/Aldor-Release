/* C classifiers may return any nonzero int. Aldor Bits1 requires exactly 1. */
#include "foam_c.h"
#include <stdio.h>

#define CHECK(width, op, value, expected) do {                         \
        int got = foamc_Flo##width##_##op(value);                      \
        if (got != (expected)) {                                      \
                fprintf(stderr, "Flo%d " #op " sample %u returned %d\n", \
                        width, i, got);                               \
                ++failed;                                             \
        }                                                             \
} while (0)

#define CHECK_WIDTH(width, value) do {                                \
        CHECK(width, IsFinite, value, !!isfinite(value));             \
        CHECK(width, IsInf,    value, !!isinf(value));                \
        CHECK(width, IsNaN,    value, !!isnan(value));                \
        CHECK(width, SignBit,  value, !!signbit(value));              \
} while (0)

int main(void)
{
        volatile double samples[] = {-INFINITY, INFINITY, -0., 0., -1., 1., NAN};
        unsigned failed = 0;
        for (unsigned i = 0; i < sizeof samples / sizeof *samples; ++i) {
                double d = samples[i];
                float f = (float)d;
                CHECK_WIDTH(32, f);
                CHECK_WIDTH(64, d);
        }
        return failed != 0;
}
