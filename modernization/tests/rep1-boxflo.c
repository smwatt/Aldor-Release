/* BoxFlo numerical/codec contract; C99 and C++20 share the same source.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#include <fenv.h>
#include <inttypes.h>
#include <stdio.h>
#include "foamc_boxflo.h"

static unsigned checks;
#define CHECK(c) do { ++checks; if (!(c)) { \
        fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); return 1; \
} } while (0)

int main(void)
{
        unsigned op;
        uint64_t x, y, expected, bits, decoded;
        FoamBoxWord box, saved;
        uint32_t data, oldData;
        FoamBoxCode code, oldCode;
        static const uint32_t payloads[] = {0, 1, UINT32_C(0x80000000), UINT32_MAX};
        static const FoamBoxCode codes[] = {0, 1, UINT16_C(0x8000), UINT16_MAX};
        unsigned i, j;

        CHECK(fesetround(FE_TONEAREST) == 0);
        CHECK(sizeof(FoamBox) == sizeof(FoamBoxWord));
        CHECK(FOAM_BOX_FLO == FOAM_BOX_QNAN);
        CHECK(foamBoxOfFloBits(0, NULL) == FOAM_BOX_BAD_ARGUMENT);
        CHECK(!foamBoxAsFloBits(0, NULL));
        decoded = UINT64_MAX;
        CHECK(foamBoxFloNormalizeBitsAtPrecision(0, 0, &decoded) == FOAM_BOX_BAD_ARGUMENT);
        CHECK(decoded == UINT64_MAX);
        CHECK(foamBoxFloNormalizeBitsAtPrecision(0, 54, &decoded) == FOAM_BOX_BAD_ARGUMENT);
        CHECK(decoded == UINT64_MAX);
        CHECK(foamBoxFloNormalizeBitsAtPrecision(0, 50, NULL) == FOAM_BOX_BAD_ARGUMENT);
        CHECK(foamBoxFloNormalizeBitsAtPrecision(UINT64_C(0x3ff0000000000004), 53, &decoded) == FOAM_BOX_OK);
        CHECK(decoded == UINT64_C(0x3ff0000000000004));
        CHECK(foamBoxFloNormalizeBitsAtPrecision(UINT64_C(0x3ff0000000000004), 50, &decoded) == FOAM_BOX_OK);
        CHECK(decoded == UINT64_C(0x3ff0000000000000));
        CHECK(foamBoxFloNormalizeBitsAtPrecision(UINT64_C(0x3ff000000000000c), 50, &decoded) == FOAM_BOX_OK);
        CHECK(decoded == UINT64_C(0x3ff0000000000010));
        CHECK(foamBoxOfUData(0, &box) == FOAM_BOX_OK);
        decoded = UINT64_MAX;
        CHECK(!foamBoxAsFloBits(box, &decoded) && decoded == UINT64_MAX);
        CHECK(!foamBoxAsSpecial(box, &data, &code));
        for (i = 0; i < sizeof(payloads) / sizeof(payloads[0]); ++i) {
                for (j = 0; j < sizeof(codes) / sizeof(codes[0]); ++j) {
                        CHECK(foamBoxOfSData(payloads[i], codes[j], &box) == FOAM_BOX_OK);
                        CHECK(foamBoxAsSpecial(box, &data, &code));
                        CHECK(data == payloads[i] && code == codes[j]);
                        CHECK(!foamBoxAsSpecial(box, NULL, &code));
                        CHECK(!foamBoxAsSpecial(box, &data, NULL));
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
                        {
                                unsigned b;
                                for (b = FOAM_BOX_TAG_BITC + FOAM_BOX_CODE_BITC + FOAM_BOX_SDATA_BITC;
                                     b < FOAM_BOX_CARRIER_BITS; ++b) {
                                        data = oldData = UINT32_C(0x12345678);
                                        code = oldCode = UINT16_C(0x1234);
                                        CHECK(!foamBoxAsSpecial(box | (UINT64_C(1) << b), &data, &code));
                                        CHECK(data == oldData && code == oldCode);
                                }
                        }
#else
                        oldData = data;
                        oldCode = code;
                        CHECK(oldData == payloads[i] && oldCode == codes[j]);
#endif
                }
        }
        while (scanf("%u %" SCNx64 " %" SCNx64 " %" SCNx64,
                     &op, &x, &y, &expected) == 4) {
                double a = foamc_f64_from_bits(x), b = foamc_f64_from_bits(y), result;
                switch (op) {
                case 0: bits = foamBoxFloNormalizeBits(x); break;
                case 1: result = foamc_boxflo_add(a, b); bits = foamc_f64_bits(result); break;
                case 2: result = foamc_boxflo_sub(a, b); bits = foamc_f64_bits(result); break;
                case 3: result = foamc_boxflo_mul(a, b); bits = foamc_f64_bits(result); break;
                case 4: result = foamc_boxflo_div(a, b); bits = foamc_f64_bits(result); break;
                case 5: result = foamc_boxflo_neg(a); bits = foamc_f64_bits(result); break;
                case 6: result = foamc_boxflo_abs(a); bits = foamc_f64_bits(result); break;
                default: CHECK(0); return 1;
                }
                if (bits != expected) {
                        fprintf(stderr, "op=%u x=%016" PRIx64 " y=%016" PRIx64
                                " got=%016" PRIx64 " expected=%016" PRIx64 "\n",
                                op, x, y, bits, expected);
                }
                CHECK(bits == expected);
                CHECK(foamBoxFloNormalizeBits(bits) == bits);
                CHECK(foamBoxOfFloBits(bits, &box) == FOAM_BOX_OK);
                CHECK(box == bits && foamBoxTag(box) == FOAM_BOX_FLO);
                CHECK(foamBoxAsFloBits(box, &decoded) && decoded == bits);
                CHECK(foamc_f64_bits(foamc_boxflo_from_f64(foamc_f64_from_bits(bits))) == bits);
                CHECK(foamc_boxflo_sgn(foamc_f64_from_bits(bits)) ==
                      (bits >> 63 ? -INT64_C(1) : INT64_C(1)));
                if (op == 0 && x != bits) {
                        saved = box;
                        CHECK(foamBoxOfFloBits(x, &box) == FOAM_BOX_UNREPRESENTABLE);
                        CHECK(box == saved);
                        decoded = UINT64_MAX;
                        CHECK(!foamBoxAsFloBits(x, &decoded));
                        CHECK(decoded == UINT64_MAX);
                }
        }
        CHECK(feof(stdin));
        printf("REP1 BoxFlo PASS=%u FAIL=0 SKIP=0\n", checks);
        return 0;
}
