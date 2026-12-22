#include "foamc_core.h"

#include <fenv.h>
#include <inttypes.h>
#include <stdio.h>

static int checks;

static int check_u64(uint64_t actual, uint64_t expected) {
    ++checks;
    return actual == expected;
}

int main(void) {
    static const int host_modes[] = {
        FE_TONEAREST, FE_TOWARDZERO, FE_UPWARD, FE_DOWNWARD
    };
    size_t i;

    for (i = 0; i < sizeof(host_modes) / sizeof(host_modes[0]); ++i) {
        uint64_t result = 0;
        foamc_bits128 integer = {UINT64_C(16777217), 0};
        foamc_bits128 integer_result = {0, 0};

        if (fesetround(host_modes[i]) != 0) return 1;
        if (foamc_integer_to_float_bits(integer, 32, FOAMC_UNSIGNED, 32,
                FOAMC_ROUND_NEAREST, FOAMC_CONVERT_IEEE, &result) != FOAMC_OK)
            return 2;
        if (!check_u64(result, UINT64_C(0x4b800000))) return 3;
        if (foamc_integer_to_float_bits(integer, 32, FOAMC_UNSIGNED, 32,
                FOAMC_ROUND_UP, FOAMC_CONVERT_IEEE, &result) != FOAMC_OK)
            return 4;
        if (!check_u64(result, UINT64_C(0x4b800001))) return 5;

        if (foamc_float_convert_bits(UINT64_C(0x3ff0000010000000), 64, 32,
                FOAMC_ROUND_NEAREST, FOAMC_CONVERT_IEEE, &result) != FOAMC_OK)
            return 6;
        if (!check_u64(result, UINT64_C(0x3f800000))) return 7;
        if (foamc_float_convert_bits(UINT64_C(0x3ff0000010000000), 64, 32,
                FOAMC_ROUND_UP, FOAMC_CONVERT_IEEE, &result) != FOAMC_OK)
            return 8;
        if (!check_u64(result, UINT64_C(0x3f800001))) return 9;

        if (foamc_float_to_integer_bits(UINT64_C(0x3ff8000000000000), 64, 32,
                FOAMC_SIGNED, FOAMC_ROUND_NEAREST, FOAMC_CONVERT_IEEE,
                &integer_result) != FOAMC_OK)
            return 10;
        if (!check_u64(integer_result.lo, UINT64_C(2))) return 11;
        if (foamc_float_to_integer_bits(UINT64_C(0x3ff8000000000000), 64, 32,
                FOAMC_SIGNED, FOAMC_ROUND_ZERO, FOAMC_CONVERT_IEEE,
                &integer_result) != FOAMC_OK)
            return 12;
        if (!check_u64(integer_result.lo, UINT64_C(1))) return 13;
    }

    (void)fesetround(FE_TONEAREST);
    printf("PASS %d FENV-independent conversion checks\n", checks);
    return 0;
}
