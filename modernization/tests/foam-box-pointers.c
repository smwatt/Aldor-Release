/* Native Box pointer domains. No synthetic address is dereferenced. */
#include "foam_c.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned checks;
static uint64_t image;
#define CHECK(test) do { assert(test); ++checks; } while (0)

static void
check_address(uintptr_t address, int fits)
{
        unsigned tag, code;
        CHECK(foamBoxPointerFits(address) == fits);
        for (tag = FOAM_BOX_RPTR; tag <= FOAM_BOX_MNODE; ++tag) {
                for (code = 0; code < 8; ++code) {
                        FoamBoxWord w = 123;
                        uintptr_t direct = 0, gc = 0;
                        int status = foamBoxOfPointer(address, tag, code, &w);
                        if (!fits) {
                                CHECK(status == FOAM_BOX_UNREPRESENTABLE && w == 123);
                                continue;
                        }
                        CHECK(status == FOAM_BOX_OK && foamBoxTag(w) == tag);
                        CHECK(foamBoxAsPointer(w, &direct) && direct == address);
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
                        CHECK((w & UINT64_C(0xffffffffffff)) == (address | code));
#endif
                        if (tag == FOAM_BOX_RPTR)
                                CHECK(!foamBoxGcReferent(w, &gc));
                        else
                                CHECK(foamBoxGcReferent(w, &gc) && gc == address);
                }
        }
}

#if FOAM_BOX_REP == FOAM_BOX_NANBOX
static void *
bad_address(size_t bytes, int refs, void *context)
{
        (void) bytes;
        (void) refs;
        return context;
}
#endif

int main(void)
{
        static const int64_t numbers[] = {
                -INT64_C(140737488355328), -1, 0, 1, INT64_C(140737488355327)
        };
        uint64_t stack;
        void *foreign = malloc(64);
        size_t i;
        fiInitialiseFpu();
        void *managed = fi0Alloc(sizeof(uint64_t), CENSUS_Rec);
        CHECK(foreign && managed);
        printf("image=%p stack=%p foreign=%p managed=%p\n",
               (void *)&image, (void *)&stack, foreign, managed);
        check_address((uintptr_t) &image, 1);
        check_address((uintptr_t) &stack, 1);
        check_address((uintptr_t) foreign, 1);
        check_address((uintptr_t) managed, 1);
        check_address(0, 1);
        check_address(1, 0);
        check_address(7, 0);
        check_address(8, 1);
        check_address(UINT64_C(0x7ffffffffff8), 1);
        check_address(UINT64_C(0x800000000000), 1);
        check_address(UINT64_C(0xfffffffffff8), 1);
        check_address(UINT64_C(0xffffffffffff), 0);
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
        {
                const uintptr_t invalid[] = {
                        UINT64_C(0x1000000000000), UINT64_C(0x8000000000000),
                        UINT64_C(0x0100000000001000), UINT64_C(0xffff800000000000),
                        UINT64_C(0xfffffffffffffff8)
                };
                for (i = 0; i < sizeof invalid / sizeof *invalid; ++i) {
                        FoamBoxWord w = 123;
                        check_address(invalid[i], 0);
                        CHECK(foamBoxOfCell(bad_address, (void *) invalid[i], 1,
                                            NULL, 0, NULL, &w) == FOAM_BOX_UNREPRESENTABLE);
                        CHECK(w == 123);
                }
        }
#else
        check_address(UINT64_C(0x1000000000000), 1);
        check_address(UINT64_C(0xffff800000000000), 1);
#endif
        for (i = 0; i < sizeof numbers / sizeof *numbers; ++i) {
                FoamBoxWord w;
                int64_t n;
                CHECK(foamBoxOfIData(numbers[i], &w) == FOAM_BOX_OK);
                CHECK(foamBoxAsIData(w, &n) && n == numbers[i]);
        }
        free(foreign);
        printf("BOX POINTERS PASS %u\n", checks);
        return 0;
}
