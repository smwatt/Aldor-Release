/* Valid primitive values and the actual Generic codec are separate from
 * nominal domain membership, arbitrary IR validity and owner-liveness facts. */
#include "axltop.h"
#include "foamrepr.h"
#define FOAM_BOX_NO_LEGACY_TYPE_ALIAS 1
#include "foam_box.h"
#undef FOAM_BOX_NO_LEGACY_TYPE_ALIAS
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <initializer_list>

static unsigned passed, failed;
static void check(bool condition, const char *message)
{
        if (condition) ++passed;
        else { ++failed; std::fprintf(stderr, "CHECK failed: %s\n", message); }
}
#define CHECK(condition) check(condition, #condition)

static bool same(const FoamBoxIntegerEncoding &a, const FoamBoxIntegerEncoding &b)
{
        return a.carrierBits == b.carrierBits &&
               a.representation == b.representation && a.valueBits == b.valueBits &&
               a.payloadBits == b.payloadBits && a.primaryClasses == b.primaryClasses;
}
static bool same(const FoamBoxPrimaryImage &a, const FoamBoxPrimaryImage &b)
{
        return a.carrierBits == b.carrierBits &&
               a.representation == b.representation &&
               a.primaryClasses == b.primaryClasses;
}
static aldor::scalar::Target target(unsigned representation)
{
        aldor::scalar::Target t;
        t.wordWidth = t.sintWidth = t.boxWidth = 64;
        t.boxRepresentation = representation;
        return t;
}
struct Expected { FoamTag carrier; unsigned bits, primary; };
static const Expected expected[] = {
        {FOAM_Char, 8, FOAM_BOX_UDATA},
        {FOAM_Byte, 8, FOAM_BOX_UDATA}, {FOAM_HInt, 16, FOAM_BOX_IDATA},
        {FOAM_Bits1, 1, FOAM_BOX_UDATA}, {FOAM_Bits2, 2, FOAM_BOX_UDATA},
        {FOAM_Bits4, 4, FOAM_BOX_UDATA}, {FOAM_Bits8, 8, FOAM_BOX_UDATA},
        {FOAM_Bits16, 16, FOAM_BOX_UDATA}, {FOAM_Bits32, 32, FOAM_BOX_UDATA}
};
static const Expected *known(FoamTag tag)
{
        for (const auto &e: expected) if (e.carrier == tag) return &e;
        return nullptr;
}
static Foam callOf(Foam value)
{
        while (value && foamTag(value) == FOAM_Cast) value = value->foamCast.expr;
        return value && foamTag(value) == FOAM_BCall ? value : nullptr;
}
static void roundtrip(const Expected &e, std::uint64_t seed)
{
        FoamBoxWord box = 0;
        if (e.primary == FOAM_BOX_IDATA) {
                const std::int64_t bound = INT64_C(1) << (e.bits - 1);
                const std::int64_t value = std::int64_t(seed & (2 * bound - 1)) - bound;
                std::int64_t got = 0;
                CHECK(foamBoxOfInt32Bits(std::uint32_t(std::int32_t(value)), &box) == FOAM_BOX_OK);
                CHECK(foamBoxTag(box) == e.primary);
                CHECK(foamBoxAsIData(box, &got) && got == value);
        }
        else {
                const std::uint64_t value = seed & ((UINT64_C(1) << e.bits) - 1);
                std::uint64_t got = 0;
                CHECK(foamBoxOfUData(value, &box) == FOAM_BOX_OK);
                CHECK(foamBoxTag(box) == e.primary);
                CHECK(foamBoxAsUData(box, &got) && got == value);
        }
}
int main(int argc, char **argv)
{
        if (argc == 2 && !std::strcmp(argv[1], "--force-failure"))
                check(false, "forced verification");
        else if (argc != 1) return 2;
        else {
                osInit(); dbInit(); sxiInit(); foamInit();
                for (unsigned representation: {FOAM_BOX_LOBOX, FOAM_BOX_NANBOX}) {
                        const auto t = target(representation);
                        for (int tag = 0; tag < FOAM_TAG_LIMIT; ++tag) {
                                FoamBoxIntegerEncoding out = {9, 10, 11, 12, 13};
                                const auto before = out;
                                const auto e = known(FoamTag(tag));
                                FoamBoxPrimaryImage image = {9, 10, 11};
                                const auto imageBefore = image;
                                const bool imageKnown = foamGenericPrimaryImageInfo(FoamTag(tag), t, &image);
                                const bool legacyFloat = tag == FOAM_SFlo;
                                CHECK(imageKnown == (bool(e) || legacyFloat));
                                if (!imageKnown) CHECK(same(image, imageBefore));
                                else if (e || legacyFloat) {
                                        CHECK(image.carrierBits == 64 && image.representation == representation);
                                        CHECK(image.primaryClasses == (1u << (legacyFloat ? unsigned(FOAM_BOX_SDATA) : e->primary)));
                                        Foam adapted = foamGenericAdapt(FoamTag(tag), foamNewLoc(0), false);
                                        Foam call = callOf(adapted);
                                        CHECK(call && call->foamBCall.op ==
                                              (legacyFloat ? FOAM_BVal_BoxFlo32 :
                                               e->primary == FOAM_BOX_IDATA ? FOAM_BVal_BoxInt32 : FOAM_BVal_BoxBits32));
                                        foamFree(adapted);
                                }
                                const bool ok = foamGenericIntegerEncodingInfo(FoamTag(tag), t, &out);
                                CHECK(ok == bool(e));
                                if (!ok || !e) { CHECK(same(out, before)); continue; }
                                CHECK(out.carrierBits == 64 && out.representation == representation);
                                CHECK(out.valueBits == e->bits);
                                CHECK(out.payloadBits == (representation == FOAM_BOX_LOBOX ? 61u : 48u));
                                CHECK(out.primaryClasses == (1u << e->primary));
                                Foam adapted = foamGenericAdapt(e->carrier, foamNewLoc(0), false);
                                Foam call = callOf(adapted);
                                CHECK(call && call->foamBCall.op ==
                                      (e->primary == FOAM_BOX_IDATA ? FOAM_BVal_BoxInt32 : FOAM_BVal_BoxBits32));
                                foamFree(adapted);
                                if (representation != FOAM_BOX_REP) continue;
                                roundtrip(*e, 0); roundtrip(*e, UINT64_MAX);
                                roundtrip(*e, UINT64_C(1) << (e->bits - 1));
                                std::uint64_t seed = UINT64_C(0xb4d8e3c79a261f05);
                                for (unsigned i = 0; i < 16; ++i) {
                                        seed = seed * UINT64_C(6364136223846793005) + 1;
                                        roundtrip(*e, seed);
                                }
                        }
                        for (unsigned bad = 0; bad < 7; ++bad) {
                                auto unknown = t;
                                if (bad == 0) unknown.wordWidth = 0;
                                if (bad == 1) unknown.wordWidth = 32;
                                if (bad == 2) unknown.sintWidth = 32;
                                if (bad == 3) unknown.boxWidth = 0;
                                if (bad == 4) unknown.boxWidth = 32;
                                if (bad == 5) unknown.boxRepresentation = 0;
                                if (bad == 6) unknown.boxRepresentation = 99;
                                FoamBoxIntegerEncoding out = {9, 10, 11, 12, 13};
                                const auto before = out;
                                CHECK(!foamGenericIntegerEncodingInfo(FOAM_Bits32, unknown, &out));
                                CHECK(same(out, before));
                                for (FoamTag carrier: {FOAM_Bits32, FOAM_SFlo}) {
                                        FoamBoxPrimaryImage image = {9, 10, 11};
                                        const auto imageBefore = image;
                                        CHECK(!foamGenericPrimaryImageInfo(carrier, unknown, &image));
                                        CHECK(same(image, imageBefore));
                                }
                        }
                        CHECK(!foamGenericIntegerEncodingInfo(FOAM_Bits32, t, nullptr));
                        CHECK(!foamGenericPrimaryImageInfo(FOAM_Bits32, t, nullptr));
                        CHECK(!foamGenericPrimaryImageInfo(FOAM_SFlo, t, nullptr));
                        FoamBoxIntegerEncoding out = {9, 10, 11, 12, 13};
                        const auto before = out;
                        // A declared enum marker is a valid C++ value, although
                        // it is not a primitive carrier. Do not forge an enum
                        // value outside its range: that would be C++ undefined.
                        CHECK(!foamGenericIntegerEncodingInfo(FOAM_TAG_LIMIT, t, &out));
                        CHECK(same(out, before));
                        FoamBoxPrimaryImage image = {9, 10, 11};
                        const auto imageBefore = image;
                        CHECK(!foamGenericPrimaryImageInfo(FOAM_TAG_LIMIT, t, &image));
                        CHECK(same(image, imageBefore));
                }
                // The actual legacy binary32 codec stores its bits under SData
                // code3. It is not the reduced-binary64 Flo codec. This checks
                // the shared encoder's primary image, not float arithmetic,
                // a nominal refinement or an ABI-wide NaN payload guarantee.
                for (std::uint32_t bits: {UINT32_C(0), UINT32_C(0x80000000),
                        UINT32_C(0x3f800000), UINT32_C(0x7f800000),
                        UINT32_C(0x7fc00001), UINT32_C(0xffffffff)}) {
                        FoamBoxWord box = 0;
                        std::uint32_t got = 0; FoamBoxCode code = 0;
                        CHECK(foamBoxOfSData(bits, UINT16_C(3), &box) == FOAM_BOX_OK);
                        CHECK(foamBoxTag(box) == FOAM_BOX_SDATA);
                        CHECK(foamBoxTag(box) != FOAM_BOX_FLO);
                        CHECK(foamBoxAsSData(box, &got, &code) && got == bits && code == 3);
                }
                // Bool is opaque Word storage. Existing compatibility rules do
                // not establish canonical0/1 for every legacy/foreign payload.
                // Individual constant recognition is not a carrier-wide proof.
                bool logical = false;
                Foam zero = foamNewBool(0), one = foamNewBool(1), legacyBool = foamNewBool(2);
                CHECK(foamBoolConstantValue(zero, logical) && !logical);
                CHECK(foamBoolConstantValue(one, logical) && logical);
                CHECK(!foamBoolConstantValue(legacyBool, logical));
                foamFree(zero); foamFree(one); foamFree(legacyBool);
                // The selected legacy codec is not the direct IData encoder,
                // even for an individual value of zero or a narrow source range.
                Foam legacy = foamGenericAdapt(FOAM_SInt, foamNewLoc(0), false);
                Foam call = callOf(legacy);
                CHECK(call && call->foamBCall.op == FOAM_BVal_BoxInt64);
                foamFree(legacy);
                FoamBoxWord legacyZero = 0;
                CHECK(foamBoxOfSData(0, 7, &legacyZero) == FOAM_BOX_OK);
                CHECK(foamBoxTag(legacyZero) == FOAM_BOX_SDATA);
                CHECK(foamBoxTag(legacyZero) != FOAM_BOX_IDATA);
        }
        std::printf("REP1 Generic encoding PASS=%u FAIL=%u SKIP=0\n", passed, failed);
        return failed != 0;
}
