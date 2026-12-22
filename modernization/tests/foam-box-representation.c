#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "foam_box.h"

static void *
test_alloc(size_t bytes, int contains_managed_ref, void *closure)
{
	(void)contains_managed_ref;
	(void)closure;
	return malloc(bytes);
}

int
main(void)
{
	FoamBox box;
	FoamBoxCell *cell;
	FoamBoxTag tag;
	FoamBoxCode code;
	uint64_t u;
	int64_t i;
	uint32_t small;
	uintptr_t pointer;
	uint8_t bytes[8] = { 0, 1, 2, 3, 4, 5, 6, 7 };
	int referent = 17;

	assert(FOAM_BOX_TAG_BITC == 3 && FOAM_BOX_CODE_BITC == 16);
	assert(foamBoxOfUData(42, &box) == FOAM_BOX_OK);
	assert(foamBoxTag(box) == FOAM_BOX_UDATA);
	assert(foamBoxAsUData(box, &u) && u == 42);
	assert(foamBoxOfIData(-42, &box) == FOAM_BOX_OK);
	assert(foamBoxTag(box) == FOAM_BOX_IDATA);
	assert(foamBoxAsIData(box, &i) && i == -42);

#if FOAM_BOX_REP == FOAM_BOX_LOBOX
	assert(foamBoxOfUData((UINT64_C(1) << 61) - 1, &box) == FOAM_BOX_OK);
	assert(foamBoxAsUData(box, &u) && u == (UINT64_C(1) << 61) - 1);
	assert(foamBoxOfUData(UINT64_C(1) << 61, &box) == FOAM_BOX_NEEDS_CELL);
	assert(foamBoxOfIData(-(INT64_C(1) << 60), &box) == FOAM_BOX_OK);
	assert(foamBoxAsIData(box, &i) && i == -(INT64_C(1) << 60));
#else
	assert(foamBoxOfUData((UINT64_C(1) << 48) - 1, &box) == FOAM_BOX_OK);
	assert(foamBoxAsUData(box, &u) && u == (UINT64_C(1) << 48) - 1);
	assert(foamBoxOfUData(UINT64_C(1) << 48, &box) == FOAM_BOX_NEEDS_CELL);
	assert(foamBoxOfIData(-(INT64_C(1) << 47), &box) == FOAM_BOX_OK);
	assert(foamBoxAsIData(box, &i) && i == -(INT64_C(1) << 47));
#endif

	assert(foamBoxOfSData(UINT32_C(0xdeadbeef), UINT16_C(0x1234), &box) == FOAM_BOX_OK);
	assert(foamBoxTag(box) == FOAM_BOX_SDATA);
	assert(foamBoxAsSData(box, &small, &code));
	assert(small == UINT32_C(0xdeadbeef) && code == UINT16_C(0x1234));

	for (tag = FOAM_BOX_RPTR; tag <= FOAM_BOX_MNODE; ++tag) {
		assert(foamBoxIsPtrTag(tag));
		assert(foamBoxIsMPtrTag(tag) == (tag == FOAM_BOX_MLEAF || tag == FOAM_BOX_MNODE));
		assert(foamBoxOfPointer((uintptr_t)UINT64_C(0x0000123456789000), tag, 5, &box) == FOAM_BOX_OK);
		assert(foamBoxTag(box) == tag && foamBoxIsPtr(box));
		assert(foamBoxCode(box) == 5);
		assert(foamBoxAsPointer(box, &pointer));
		assert(pointer == (uintptr_t)UINT64_C(0x0000123456789000));
		assert(foamBoxGcReferent(box, &pointer) == (tag == FOAM_BOX_MLEAF || tag == FOAM_BOX_MNODE));
	}
	assert(!foamBoxIsPtrTag(FOAM_BOX_RSVD));
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
	assert(foamBoxOfPointer((uintptr_t)UINT64_C(0x0001000000000000),
	                        FOAM_BOX_MNODE, 0, &box) == FOAM_BOX_UNREPRESENTABLE);
#else
	assert(foamBoxOfPointer((uintptr_t)UINT64_C(0x0001000000000000),
	                        FOAM_BOX_MNODE, 0, &box) == FOAM_BOX_OK);
#endif

	assert(foamBoxOfCell(test_alloc, NULL, UINT16_C(0x3456), bytes, sizeof(bytes),
	                     NULL, &box) == FOAM_BOX_OK);
	assert(foamBoxTag(box) == FOAM_BOX_MLEAF);
	assert(foamBoxAsCell(box, &cell));
	assert(cell->payload_kind == FOAM_BOX_CELL_SCALAR);
	assert(cell->type_code == UINT16_C(0x3456));
	assert(memcmp(cell->payload, bytes, sizeof(bytes)) == 0);
	free(cell);

	assert(foamBoxOfCell(test_alloc, NULL, UINT16_C(0x2345), NULL, 0,
	                     &referent, &box) == FOAM_BOX_OK);
	assert(foamBoxTag(box) == FOAM_BOX_MNODE && foamBoxIsMPtr(box));
	assert(foamBoxAsCell(box, &cell));
	assert(cell->payload_kind == FOAM_BOX_CELL_REFERENCE);
	assert(cell->managed_ref == &referent);
	assert(foamBoxGcReferent(box, &pointer) && pointer == (uintptr_t)cell);
	free(cell);

#if FOAM_BOX_REP == FOAM_BOX_NANBOX
	assert(foamBoxOfFlo64Bits(UINT64_C(0x7ff8000000001234), &box) == FOAM_BOX_OK);
	assert(box == UINT64_C(0x7ff8000000001234));
	assert(foamBoxOfFlo64Bits(UINT64_C(0x7ff9000000001234), &box) == FOAM_BOX_NEEDS_CELL);
	assert(foamBoxOfFlo64Bits(UINT64_C(0x7ff0123456789abc), &box) == FOAM_BOX_OK);
	assert(box == UINT64_C(0x7ff0123456789abc));
	assert(foamBoxOfFlo64Bits(UINT64_C(0xfff9123456789abc), &box) == FOAM_BOX_OK);
	assert(box == UINT64_C(0xfff9123456789abc));
#else
	assert(foamBoxOfFlo64Bits(UINT64_C(0x7ff8000000001234), &box) == FOAM_BOX_NEEDS_CELL);
#endif

	printf("foam-box-representation %s PASS\n",
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
	       "LoBox"
#else
	       "NanBox"
#endif
	);
	return 0;
}
