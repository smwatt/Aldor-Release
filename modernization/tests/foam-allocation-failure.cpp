/* Deterministic provider failure, never system memory exhaustion. The real
 * storage implementation and real fiClosMakeFun are linked into this test. */
#include "axlgen.h"
#include "opsys.h"
#include "storeconcept.hpp"
#include "axlgen0.h"
#include "btree.h"
#include "memclim.h"
#include "util.h"
#include <cstdlib>
#include <cerrno>
#include <new>
#include <limits>
#if defined(OS_UNIX)
#include <sys/mman.h>
#include <unistd.h>
#endif
#if defined(OS_WINDOWS)
#include <windows.h>
#endif
#include <setjmp.h>

static bool rejectProvider;
static bool rejectManaged;
static unsigned rejected, attempts, rejectFirst;
static void *providerAlloc(ULong *);
static void *providerMalloc(size_t);
static void *providerRealloc(void *, size_t);
static struct osMemMap **emptyRoots(int);
#define osAlloc providerAlloc
#define malloc providerMalloc
#define realloc providerRealloc
#define osMemMap(mask) emptyRoots(mask)
#ifndef ALDOR_ALLOCATION_STORE_FILE
#define ALDOR_ALLOCATION_STORE_FILE "store.cpp"
#endif
#include ALDOR_ALLOCATION_STORE_FILE
#undef osAlloc
#undef malloc
#undef realloc
#undef osMemMap
#include "foam_c.h"
#ifdef ALDOR_ALLOCATION_COMPILER
/* axlcomp.h/comsg.h are compiler-role headers; their full type graph conflicts
 * with the runtime's FoamBox alias. These are their exact entry signatures. */
extern MostAlignedType *compStoreError(int);
extern void comsgOpen(void);
static unsigned compilerHandlerCalls;
static MostAlignedType *compilerHandler(int err)
{
        if (++compilerHandlerCalls != 1) {
                fputs("RECURSIVE MANAGED ALLOCATION\n", stderr); _Exit(90);
        }
        return compStoreError(err);
}
#endif
#ifdef ALDOR_ALLOCATION_PROBE_FILE
#undef stoAlloc
#undef stoFree
#define stoAlloc __stoAlloc
#define stoFree __stoFree
#include ALDOR_ALLOCATION_PROBE_FILE
#endif

static bool refuse()
{
        ++attempts;
        if (rejectProvider || rejected < rejectFirst) { ++rejected; return true; }
        return false;
}
static void *providerAlloc(ULong *size)
{
        if (refuse()) { *size = 0; return NULL; }
        return osAlloc(size);
}
static void *providerMalloc(size_t size)
{
        return refuse() ? NULL : malloc(size);
}
static void *providerRealloc(void *p, size_t size)
{
        return refuse() ? NULL : realloc(p, size);
}
static struct osMemMap **emptyRoots(int)
{
        static struct osMemMap end = {OSMEM_END, NULL, NULL};
        static struct osMemMap *map[] = {&end};
        return map;
}
static MostAlignedType *nullHandler(int)
{
        fputs("CUSTOM NULL HANDLER\n", stderr);
        return NULL;
}
static MostAlignedType *exitHandler(int) { _Exit(17); }
static MostAlignedType *replacement;
static MostAlignedType *replacementHandler(int) { return replacement; }
static jmp_buf recovery;
static MostAlignedType *recoverHandler(int err)
{
        if (err != StoErr_OutOfMemory) _Exit(81);
        longjmp(recovery, 1);
}
static void fail(const char *msg)
{
        fprintf(stderr, "FAIL %s\n", msg); exit(82);
}
static void allocatingExitCleanup(int)
{
        fputs("ALLOCATION-UNSAFE EXIT CLEANUP\n", stderr);
        (void)__stoAlloc(0, 64);
        _Exit(91);
}
/* Occupy existing raw backing through the real allocator before refusing new
 * backing. Failure tests must not assume a particular initial pool capacity.
 * GC is already Never here, so these test-owned allocations cannot be reclaimed. */
static void occupyRawBacking()
{
#if STO_USE == 1
        /* Warm both BTree and DLL bookkeeping before sizing a raw run. Keep
         * the final ordinary object allocated, so no full warm section remains
         * available to satisfy a later maximum-section request. */
        ULong warmSize = FixedSizeMax + MixedSizeQuantum;
        void *warm = __stoAlloc(0, warmSize);
        __stoFree(warm);
        warm = __stoAlloc(0, warmSize);
        *(volatile unsigned char *)warm = 0x5a;
        while (Length beforeFree = pgmapCountFree()) {
                Length longest = 0, count = 0;
                for (Length page = 0; page < pgMapSize; ++page) {
                        count = pgMap[page] == PgFree ? count + 1 : 0;
                        if (count > longest) longest = count;
                }
                if (!longest) fail("raw backing enumeration");
                ULong payload = fixedSize[0];
                if (longest >= MixedSizePgGroup) {
                        Length quanta = sectQmCount(longest, MixedSizeQuantum);
                        if (!quanta || (ULong)quanta > std::numeric_limits<ULong>::max() / MixedSizeQuantum)
                                fail("raw backing capacity overflow");
                        ULong capacity = (ULong)quanta * MixedSizeQuantum;
                        if (capacity <= MxMemHeadSize) fail("raw backing header capacity");
                        payload = capacity - MxMemHeadSize;
                }
                Length afterFree;
                do {
                        ULong owned = stoBytesOwn, allocated = stoBytesAlloc;
                        unsigned beforeAttempts = attempts;
                        void *held = __stoAlloc(0, payload);
                        if (!held || __stoSize(held) < payload || stoBytesAlloc <= allocated ||
                            stoBytesOwn != owned || attempts != beforeAttempts)
                                fail("occupying existing backing must not acquire new backing");
                        *(volatile unsigned char *)held = 0x5a;
                        afterFree = pgmapCountFree();
                        if (afterFree > beforeFree) fail("raw backing grew while being occupied");
                        /* A fixed class can first use its existing free slots. */
                } while (afterFree == beforeFree);
                if (afterFree >= beforeFree) fail("raw backing must decrease");
        }
#endif
}
int main(int argc, char **argv)
{
        if (argc != 2) return 83;
        const char *mode = argv[1];
        exitSetHandler(allocatingExitCleanup);
        if (!strcmp(mode, "initialization")) {
                rejectProvider = true;
                (void)__stoAlloc(0, 64);
                fail("initialization failure returned");
        }
        stoCtl(StoCtl_GcLevel, StoCtl_GcLevel_Never);
        void *old = __stoAlloc(0, 64);
        memset(old, 0x35, 64);
#ifdef ALDOR_ALLOCATION_COMPILER
        if (!strcmp(mode, "compiler") || !strcmp(mode, "compiler-initialization")) {
                osInit();
                comsgOpen();
                stoSetHandler(compilerHandler);
                rejectManaged = true;
                if (!strcmp(mode, "compiler-initialization"))
                        compStoreError(StoErr_CantBuild);
                (void)__stoAlloc(0, 64);
                fail("compiler exhaustion returned");
        }
#endif
        if (!strcmp(mode, "success")) {
                old = __stoResize(old, 8192);
                if (__stoSize(old) < 8192) fail("resize result capacity");
                for (unsigned i = 0; i < 64; ++i)
                        if (((unsigned char *)old)[i] != 0x35) fail("resize transport");
                __stoFree(old);
                puts("ALLOCATION SUCCESS PASS 65"); return 0;
        }
        if (!strcmp(mode, "zero")) {
                void *p = __stoAlloc(0, 0);
#if STO_USE == 1
                if (p) fail("BTree zero allocation changed");
                rejectProvider = true;
                if (__stoAlloc(0, 0)) fail("BTree zero under provider failure");
#else
                if (!p || __stoSize(p) != 0) fail("layered zero allocation changed");
#endif
                puts("ZERO ALLOCATION PASS 2"); return 0;
        }
#if STO_USE == 1
        if (!strcmp(mode, "backoff")) {
                attempts = rejected = 0; rejectFirst = 2;
                if (!pagesAdd(16, 1) || rejected != 2 || attempts != 3)
                        fail("page provider backoff");
                rejectProvider = true;
                if (pagesAdd(16, 1)) fail("internal failure must be fallible");
                puts("INTERNAL BACKOFF PASS 4"); return 0;
        }
#else
        if (!strcmp(mode, "backoff")) {
                rejectProvider = true;
                if (SelectedStoreManager::resize(stoPtrToHdr(old),
                        stoPtrToHdr(old)->size, 1048576)) fail("manager must be fallible");
                for (unsigned i = 0; i < 64; ++i)
                        if (((unsigned char *)old)[i] != 0x35) fail("failed resize lost input");
                puts("INTERNAL BACKOFF PASS 65"); return 0;
        }
#endif
        occupyRawBacking();
        if (!strcmp(mode, "custom-null")) stoSetHandler(nullHandler);
        if (!strcmp(mode, "custom-exit")) stoSetHandler(exitHandler);
        if (!strcmp(mode, "custom-replacement")) {
                replacement = __stoAlloc(0, 1048576);
                replacement[0] = 123;
                stoSetHandler(replacementHandler);
                rejectProvider = true;
                void *p = NULL;
                for (unsigned i = 0; i < 16 && p != replacement; ++i)
                        p = __stoAlloc(0, 1048576);
                if (p != replacement || replacement[0] != 123 || !rejected)
                        fail("handler replacement storage");
                puts("CUSTOM REPLACEMENT PASS 3"); return 0;
        }
#ifdef ALDOR_ALLOCATION_PROBE_FILE
        if (!strcmp(mode, "capacity-probe")) {
                StoErrorFun previous = stoSetHandler(NULL);
                rejectProvider = true;
                if (!testIsSmallStore()) fail("small-store recovery");
                if (stoSetHandler(previous) != stoDefaultError)
                        fail("probe did not restore handler");
                rejectProvider = false;
                if (testIsSmallStore()) fail("successful capacity probe");
                puts("CAPACITY PROBE PASS 3"); return 0;
        }
#endif
        if (!strcmp(mode, "custom-recover")) {
                StoErrorFun previous = stoSetHandler(recoverHandler);
                if (setjmp(recovery)) {
                        if (stoSetHandler(previous) != recoverHandler)
                                fail("recovery handler restoration");
                        for (unsigned i = 0; i < 64; ++i)
                                if (((unsigned char *)old)[i] != 0x35) fail("recovery lost input");
                        puts("CUSTOM RECOVERY PASS 65"); return 0;
                }
        }
        /* Warm debug bookkeeping before provider failure. */
        if (!strncmp(mode, "debug-", 6)) old = __stoAllocDebug(0, 64);
        rejectProvider = true;
        if (!strcmp(mode, "resize") || !strcmp(mode, "custom-recover"))
                old = __stoResize(old, 1048576);
        else if (!strcmp(mode, "debug-resize")) old = __stoResizeDebug(old, 1048576);
        else if (!strcmp(mode, "debug-alloc")) old = __stoAllocDebug(0, 1048576);
        else if (!strcmp(mode, "closure")) {
                for (unsigned i = 0; i < 16384; ++i) (void)fiClosMakeFun(NULL, NULL);
        }
        else {
                ULong size = !strcmp(mode, "fixed") ? 64 : 1048576;
                for (unsigned i = 0; i < 16384; ++i) {
                        old = __stoAlloc(0, size);
                        if (!old) fail("nonzero allocation returned null");
                }
        }
        fail("provider failure did not terminate");
}
