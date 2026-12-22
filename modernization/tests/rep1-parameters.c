/* Frozen REP1 parameters and existing scalar encoding boundaries.
 * Independent numerical expectations intentionally live in tests only. */
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "foam_box.h"

static unsigned checks;
#define CHECK(condition) do { \
        ++checks; \
        if (!(condition)) { \
                fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #condition); \
                return 1; \
        } \
} while (0)

/* The new query concerns the selected direct integer encoder. It must not turn
 * a width bound into a promise about another codec, a nominal type or Word. */
static int checkIntegerEncoding(void)
{
        FoamBoxIntegerEncoding facts, saved;
        FoamBoxParameters parameters;
        FoamBoxWord box;
        uint64_t state = UINT64_C(0x813ba247c91ef605), value, limit, u;
        int64_t low, signedValue, i;
        unsigned representation, primary, width, sample;

        for (representation = FOAM_BOX_LOBOX; representation <= FOAM_BOX_NANBOX;
             ++representation) {
                CHECK(foamBoxParameters(64, representation, &parameters));
                for (primary = FOAM_BOX_UDATA; primary <= FOAM_BOX_IDATA; ++primary) {
                        for (width = 1; width <= parameters.sfixBits; ++width) {
                                CHECK(foamBoxIntegerEncodingInfo(64, representation, primary,
                                                                 width, &facts));
                                CHECK(facts.carrierBits == 64 && facts.representation == representation);
                                CHECK(facts.valueBits == width && facts.payloadBits == parameters.sfixBits);
                                CHECK(facts.primaryClasses == (1u << primary));
                                if (representation != FOAM_BOX_REP) continue;
                                limit = (UINT64_C(1) << width) - 1;
                                low = -(INT64_C(1) << (width - 1));
                                for (sample = 0; sample < 12; ++sample) {
                                        state ^= state << 13; state ^= state >> 7; state ^= state << 17;
                                        value = sample == 0 ? 0 : sample == 1 ? limit :
                                                sample == 2 ? limit >> 1 : sample == 3 ? UINT64_C(1) << (width - 1) :
                                                state & limit;
                                        if (primary == FOAM_BOX_UDATA) {
                                                CHECK(foamBoxOfUData(value, &box) == FOAM_BOX_OK);
                                                CHECK(foamBoxAsUData(box, &u) && u == value);
                                        }
                                        else {
                                                signedValue = value < (UINT64_C(1) << (width - 1))
                                                        ? (int64_t)value : (int64_t)(value & (limit >> 1)) + low;
                                                CHECK(foamBoxOfIData(signedValue, &box) == FOAM_BOX_OK);
                                                CHECK(foamBoxAsIData(box, &i) && i == signedValue);
                                        }
                                        CHECK(facts.primaryClasses == (1u << foamBoxTag(box)));
                                }
                        }
                        saved = facts;
                        CHECK(!foamBoxIntegerEncodingInfo(64, representation, primary, 0, &facts));
                        CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);
                        CHECK(!foamBoxIntegerEncodingInfo(64, representation, primary,
                                                          parameters.sfixBits + 1, &facts));
                        CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);
                        CHECK(!foamBoxIntegerEncodingInfo(64, representation, primary, 64, &facts));
                        CHECK(!foamBoxIntegerEncodingInfo(64, representation, primary, UINT_MAX, &facts));
                        CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);
                }
        }
        saved = facts;
        for (primary = 0; primary <= FOAM_BOX_MNODE + 1; ++primary) {
                if (primary == FOAM_BOX_UDATA || primary == FOAM_BOX_IDATA) continue;
                CHECK(!foamBoxIntegerEncodingInfo(64, FOAM_BOX_REP, primary, 32, &facts));
                CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);
        }
        for (width = 0; width <= 128; ++width) {
                if (width == 64) continue;
                CHECK(!foamBoxIntegerEncodingInfo(width, FOAM_BOX_REP, FOAM_BOX_IDATA, 32, &facts));
                CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);
        }
        CHECK(!foamBoxIntegerEncodingInfo(64, 0, FOAM_BOX_IDATA, 32, &facts));
        CHECK(!foamBoxIntegerEncodingInfo(64, 3, FOAM_BOX_IDATA, 32, &facts));
        CHECK(!foamBoxIntegerEncodingInfo(64, FOAM_BOX_REP, FOAM_BOX_IDATA, 32, NULL));
        CHECK(memcmp(&facts, &saved, sizeof(facts)) == 0);

        /* Equal payload width does not equate actual codec class. */
        CHECK(foamBoxOfInt32Bits(UINT32_MAX, &box) == FOAM_BOX_OK);
        CHECK(foamBoxTag(box) == FOAM_BOX_IDATA);
        CHECK(foamBoxOfSData(UINT32_MAX, 7, &box) == FOAM_BOX_OK);
        CHECK(foamBoxTag(box) == FOAM_BOX_SDATA);
        return 0;
}

int main(void)
{
        FoamBoxParameters parameters, saved;
        FoamBoxWord box;
        uint64_t u, mask, state = UINT64_C(0x4a817639c025beef);
        int64_t i, low, high;
        uint32_t data;
        FoamBoxCode code;
        unsigned width;

        CHECK(foamBoxParameters(64, FOAM_BOX_LOBOX, &parameters));
        CHECK(parameters.sfixBits == 61 && parameters.sfloBits == 50);
        CHECK(parameters.sfloExponentBits == 11);
        CHECK(parameters.specialCodeBits == 16 && parameters.specialDataBits == 32);
        CHECK(foamBoxParameters(64, FOAM_BOX_NANBOX, &parameters));
        CHECK(parameters.sfixBits == 48 && parameters.sfloBits == 53);
        CHECK(parameters.sfloExponentBits == 11);
        CHECK(parameters.specialCodeBits == 16 && parameters.specialDataBits == 32);
        saved = parameters;
        for (width = 0; width <= 128; ++width) {
                if (width == 64) continue;
                CHECK(!foamBoxParameters(width, FOAM_BOX_LOBOX, &parameters));
                CHECK(!foamBoxParameters(width, FOAM_BOX_NANBOX, &parameters));
                CHECK(memcmp(&saved, &parameters, sizeof(saved)) == 0);
        }
        CHECK(!foamBoxParameters(64, 0, &parameters));
        CHECK(!foamBoxParameters(64, 3, &parameters));
        CHECK(!foamBoxParameters(64, FOAM_BOX_REP, NULL));
        CHECK(memcmp(&saved, &parameters, sizeof(saved)) == 0);
        CHECK(foamBoxParameters(64, FOAM_BOX_REP, &parameters));
        CHECK(parameters.sfixBits == FOAM_BOX_SFIX_BITC);
        CHECK(parameters.sfixBits == FOAM_BOX_IDATA_BITC);
        CHECK(parameters.sfloBits == FOAM_BOX_SFLO_BITC);
        CHECK(parameters.specialCodeBits == FOAM_BOX_CODE_BITC);
        CHECK(parameters.specialDataBits == FOAM_BOX_SDATA_BITC);

        width = parameters.sfixBits;
        mask = (UINT64_C(1) << width) - 1;
        low = -(INT64_C(1) << (width - 1));
        high = (INT64_C(1) << (width - 1)) - 1;
        CHECK(foamBoxOfUData(mask, &box) == FOAM_BOX_OK);
        CHECK(foamBoxAsUData(box, &u) && u == mask);
        CHECK(foamBoxOfUData(mask + 1, &box) == FOAM_BOX_NEEDS_CELL);
        CHECK(foamBoxOfIData(low, &box) == FOAM_BOX_OK);
        CHECK(foamBoxAsIData(box, &i) && i == low);
        CHECK(foamBoxOfIData(high, &box) == FOAM_BOX_OK);
        CHECK(foamBoxAsIData(box, &i) && i == high);
        CHECK(foamBoxOfIData(low - 1, &box) == FOAM_BOX_NEEDS_CELL);
        CHECK(foamBoxOfIData(high + 1, &box) == FOAM_BOX_NEEDS_CELL);
        CHECK(foamBoxOfUData(UINT64_MAX, &box) == FOAM_BOX_NEEDS_CELL);
        CHECK(foamBoxOfIData(INT64_MIN, &box) == FOAM_BOX_NEEDS_CELL);
        CHECK(foamBoxOfIData(INT64_MAX, &box) == FOAM_BOX_NEEDS_CELL);

        for (unsigned n = 0; n < 1024; ++n) {
                uint64_t value;
                int64_t signedValue;
                state ^= state << 13; state ^= state >> 7; state ^= state << 17;
                value = state & mask;
                /* Exact signed conversion independent of the encoder. */
                signedValue = value < (UINT64_C(1) << (width - 1))
                        ? (int64_t)value : (int64_t)(value & (mask >> 1)) + low;
                CHECK(foamBoxOfUData(value, &box) == FOAM_BOX_OK);
                CHECK(foamBoxTag(box) == FOAM_BOX_UDATA);
                CHECK(foamBoxAsUData(box, &u) && u == value);
                CHECK(foamBoxOfIData(signedValue, &box) == FOAM_BOX_OK);
                CHECK(foamBoxTag(box) == FOAM_BOX_IDATA);
                CHECK(foamBoxAsIData(box, &i) && i == signedValue);
        }
        CHECK(foamBoxOfSData(UINT32_MAX, UINT16_MAX, &box) == FOAM_BOX_OK);
        CHECK(foamBoxAsSData(box, &data, &code));
        CHECK(data == UINT32_MAX && code == UINT16_MAX);
        CHECK(checkIntegerEncoding() == 0);
        printf("REP1 parameters PASS=%u FAIL=0 SKIP=0\n", checks);
        return 0;
}
