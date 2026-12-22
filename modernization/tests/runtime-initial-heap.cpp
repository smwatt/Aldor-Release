/* Release contract: application backing capacity, compiler exclusion and failure.
 * Use the actual Store and its page map; no replacement allocator/collector. */
#include "axlgen.h"
#include "opsys.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <csetjmp>
static constexpr uint64_t requiredBacking = UINT64_C(100) * 1024 * 1024;
#ifdef CAPACITY_FAIL
static unsigned rejectedBacking;
static void *capacityAlloc(ULong *bytes) {
        if ((uint64_t)*bytes >= requiredBacking) { ++rejectedBacking; return nullptr; }
        return osAlloc(bytes);
}
#define osAlloc capacityAlloc
#endif
#include "store.cpp"
#ifdef CAPACITY_FAIL
#undef osAlloc
#endif
static unsigned checks;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr,"FAIL %s at %d\n",#x,__LINE__); return 1; } ++checks; } while (0)
#ifdef CAPACITY_FAIL
static std::jmp_buf failedInitialization;
static unsigned errors;
static int lastError;
static MostAlignedType *capacityError(int code) { ++errors; lastError=code; std::longjmp(failedInitialization,1); }
#endif
int main() {
#ifdef CAPACITY_FAIL
        stoSetHandler(capacityError);
        if (setjmp(failedInitialization) == 0) {
                (void)__stoAlloc(30, sizeof(uintptr_t));
                CHECK(false); /* CantBuild must reach the existing error handler. */
        }
        CHECK(errors == 1 && lastError == StoErr_CantBuild);
        CHECK(rejectedBacking != 0);
        CHECK(!stoIsInit);
#else
        CHECK(stoInit());
        uint64_t freeBacking = (uint64_t)pgmapCountFree() * PgSize;
#ifdef FOAM_RTS
        CHECK(freeBacking >= requiredBacking);
#else
        CHECK(freeBacking < requiredBacking);
#endif
        CHECK(stoBytesAlloc == 0);
        CHECK(gcLevel == StoCtl_GcLevel_Automatic && stoMustTag);
        CHECK(mixedPieces == nullptr && mixedFrontier == nullptr);
        for (unsigned i=0; i<FixedSizeCount; ++i) CHECK(fixedPieces[i] == nullptr);
        std::printf("initial raw backing=%llu bytes; page=%lu; owned=%lu\n",
            (unsigned long long)freeBacking, (unsigned long)PgSize, (unsigned long)stoBytesOwn);
#endif
        std::printf("INITIAL HEAP PASS %u\n", checks);
        return 0;
}
