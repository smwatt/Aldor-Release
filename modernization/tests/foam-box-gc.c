#include <assert.h>
#include <stdint.h>
#include <stdio.h>

#include "foam_c.h"
#include "foam_box.h"

#if defined(FI_NATIVE_MANAGED_BOXES) && !FI_NATIVE_MANAGED_BOXES
int main(void)
{
        puts("SKIP: native managed Box GC support is deferred to modernization milestone 4.");
        return 77;
}
#else
typedef struct {
	uint64_t value;
} TestObject;

typedef struct {
        FoamBoxWord box;
} BoxHolder;

typedef struct {
        FoamBoxWord box;
} LeafCase;

extern unsigned long fiBoxGcValidatedCandidateCount(void);
extern void fiBoxGcResetValidatedCandidateCount(void);
extern void stoRegister(int code, CBool has_pointers);
extern unsigned stoCode(void *pointer);

#if defined(__clang__) || defined(__GNUC__)
# define NOINLINE __attribute__((noinline))
#else
# define NOINLINE
#endif

static NOINLINE FoamBoxWord
make_managed_box(uint64_t value, FoamBoxTag tag)
{
	TestObject *object = (TestObject *)fi0Alloc(sizeof(*object), CENSUS_Rec);
        FoamBoxWord box;
	object->value = value;
	assert(foamBoxOfPointer((uintptr_t)object, tag, 3, &box) == FOAM_BOX_OK);
	object = NULL;
	return box;
}

static NOINLINE void
scrub_stack(void)
{
	volatile uintptr_t words[65536];
	size_t i;
	for (i = 0; i < sizeof(words) / sizeof(words[0]); ++i) words[i] = 0;
}

static NOINLINE FoamBoxWord
force_gc_through_call(FoamBoxWord value)
{
        volatile FoamBoxWord saved = value;
	scrub_stack();
	fiStoForceGC();
	return saved;
}

static void
check_mutable_box(FoamBoxWord box, uint64_t before, uint64_t after)
{
	uintptr_t pointer;
	TestObject *object;
	assert(foamBoxAsPointer(box, &pointer));
	assert(fiStoInHeap((FiPtr)pointer));
	object = (TestObject *)pointer;
	assert(object->value == before);
	object->value = after;
	assert(object->value == after);
}

static NOINLINE BoxHolder *
make_holder(void)
{
	BoxHolder *holder = (BoxHolder *)fi0Alloc(sizeof(*holder), CENSUS_Rec);
	holder->box = make_managed_box(UINT64_C(0x123456789abcdef0), FOAM_BOX_MNODE);
	return holder;
}

static NOINLINE LeafCase
make_leaf_case(void)
{
	TestObject *child = (TestObject *)fi0Alloc(sizeof(*child), CENSUS_Rec);
	TestObject *leaf;
	LeafCase result;
	child->value = UINT64_C(0xcafef00d);
	stoRegister(30, 0);
	leaf = (TestObject *)fi0Alloc(sizeof(*leaf), CENSUS_Rec);
	stoRecode(leaf, 30);
	leaf->value = (uint64_t)(uintptr_t)child;
	assert(foamBoxOfPointer((uintptr_t)leaf, FOAM_BOX_MLEAF, 2, &result.box) == FOAM_BOX_OK);
	return result;
}

static NOINLINE TestObject *
make_ordinary_pointer(void)
{
	TestObject *object = (TestObject *)fi0Alloc(sizeof(*object), CENSUS_Rec);
	object->value = UINT64_C(0x76543210);
	return object;
}

static NOINLINE FoamBoxWord
make_rptr_only(void)
{
	return make_managed_box(UINT64_C(0xfeedface), FOAM_BOX_RPTR);
}

static NOINLINE FoamBoxWord
make_integer_pointer_bits(void)
{
	TestObject *object = (TestObject *)fi0Alloc(sizeof(*object), CENSUS_Rec);
        FoamBoxWord value;
	object->value = UINT64_C(0x87654321);
	assert(ofUData((uint64_t)(uintptr_t)object, &value) == FOAM_BOX_OK);
	return value;
}

int
main(void)
{
        volatile FoamBoxWord root = make_managed_box(UINT64_C(0x1122334455667788), FOAM_BOX_MNODE);
	uintptr_t pointer;
        FoamBoxWord opaque;
	uint64_t integer_bits;
	BoxHolder *holder;
	LeafCase leaf_case;
	TestObject *ordinary;
	unsigned long before;

	/* Stack root plus call/return: no raw object pointer crosses the helper. */
	scrub_stack();
	fiBoxGcResetValidatedCandidateCount();
        root = force_gc_through_call((FoamBoxWord)root);
	assert(fiBoxGcValidatedCandidateCount() != 0);
        check_mutable_box((FoamBoxWord)root, UINT64_C(0x1122334455667788), 991);

	/* A Box stored only in a reachable managed object's field must retain it. */
	holder = make_holder();
	scrub_stack();
	fiBoxGcResetValidatedCandidateCount();
	fiStoForceGC();
	assert(fiBoxGcValidatedCandidateCount() != 0);
	check_mutable_box(holder->box, UINT64_C(0x123456789abcdef0), 992);

	/* Existing untagged managed pointers keep their established root behavior. */
	ordinary = make_ordinary_pointer();
	scrub_stack();
	fiStoForceGC();
	assert(fiStoInHeap((FiPtr)ordinary) && ordinary->value == UINT64_C(0x76543210));
	ordinary = NULL;

	/* MLeaf itself is retained; allocation metadata suppresses tracing its slot. */
	leaf_case = make_leaf_case();
	scrub_stack();
	fiBoxGcResetValidatedCandidateCount();
	fiStoForceGC();
	assert(fiBoxGcValidatedCandidateCount() != 0);
	assert(foamBoxAsPointer(leaf_case.box, &pointer));
	assert(fiStoInHeap((FiPtr)pointer));
	assert(stoCode((void *)pointer) == 30);

	/* RPtr, ordinary immediate pointer bits, and an invalid MNode are not roots. */
	root = 0;
	holder = NULL;
	leaf_case.box = 0;
	pointer = 0;
	opaque = make_rptr_only();
	assert(!foamBoxGcReferent(opaque, &pointer));
	scrub_stack();
	fiBoxGcResetValidatedCandidateCount();
	fiStoForceGC();
	assert(foamBoxAsPointer(opaque, &pointer));
	(void)fiStoInHeap((FiPtr)pointer); /* Conservative false retention is allowed. */

	opaque = make_integer_pointer_bits();
	{
		uintptr_t not_a_box_ref;
		assert(!foamBoxGcReferent(opaque, &not_a_box_ref));
	}
	scrub_stack();
	fiBoxGcResetValidatedCandidateCount();
	fiStoForceGC();
	assert(foamBoxAsUData(opaque, &integer_bits));
	integer_bits = 0;

	assert(foamBoxOfPointer((uintptr_t)UINT64_C(0x1000), FOAM_BOX_MNODE, 0, &opaque) == FOAM_BOX_OK);
	scrub_stack();
	fiStoForceGC();
	assert(foamBoxAsPointer(opaque, &pointer) && pointer == (uintptr_t)UINT64_C(0x1000));
	assert(!fiStoInHeap((FiPtr)pointer));
	pointer = 0;

#if FOAM_BOX_REP == FOAM_BOX_NANBOX
	opaque = UINT64_C(0x7ffffffffffffff8);
#else
	opaque = UINT64_C(0xfffffffffffffff7);
#endif
	assert(foamBoxIsMPtr(opaque));
	scrub_stack();
	fiStoForceGC();
	assert(foamBoxAsPointer(opaque, &pointer));
	assert(!fiStoInHeap((FiPtr)pointer));
	pointer = 0;

	/* The decoder's class filter rejects every non-managed primary tag. */
	for (before = FOAM_BOX_QNAN; before <= FOAM_BOX_RPTR; ++before) {
                FoamBoxWord word;
		uintptr_t decoded;
		if (before == FOAM_BOX_QNAN) {
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
			word = UINT64_C(0x7ff8000000000011);
#else
			word = FOAM_BOX_QNAN;
#endif
		}
		else if (before == FOAM_BOX_UDATA) assert(ofUData(0x123, &word) == FOAM_BOX_OK);
		else if (before == FOAM_BOX_IDATA) assert(ofIData(-17, &word) == FOAM_BOX_OK);
		else if (before == FOAM_BOX_SDATA) assert(ofSData(17, 2, &word) == FOAM_BOX_OK);
		else if (before == FOAM_BOX_RSVD) {
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
			word = UINT64_C(0x7ffc000000000000);
#else
			word = FOAM_BOX_RSVD;
#endif
		}
		else assert(ofRPtr((uintptr_t)UINT64_C(0x12345000), &word) == FOAM_BOX_OK);
		assert(!foamBoxGcReferent(word, &decoded));
	}

#if FOAM_BOX_REP == FOAM_BOX_NANBOX
	assert(ofFlo64Bits(UINT64_C(0x7ff8000000001234), &opaque) == FOAM_BOX_OK);
	assert(opaque == UINT64_C(0x7ff8000000001234));
	assert(ofFlo64Bits(UINT64_C(0x7ff9000000001234), &opaque) == FOAM_BOX_NEEDS_CELL);
	assert(ofFlo64Bits(UINT64_C(0xfff9123456789abc), &opaque) == FOAM_BOX_OK);
#endif

	puts("foam-box-gc PASS");
	return 0;
}

#endif
