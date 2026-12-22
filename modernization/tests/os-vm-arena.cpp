// Test the production implementation in isolation, including its watermarks.
#if defined(OS_ARENA_TEST_BYTES) && (defined(__linux__) || defined(__APPLE__))
#include <sys/mman.h>
#include <unistd.h>

static bool failProtection;

static int
testProtect(void *base, size_t bytes, int protection)
{
        if (failProtection && protection == PROT_NONE) {
                size_t page = (size_t) sysconf(_SC_PAGESIZE);
                if (bytes > page && mprotect(base, page, PROT_NONE) == 0)
                        failProtection = false;
                return -1;
        }
        return mprotect(base, bytes, protection);
}

#define mprotect testProtect
#endif
#include "opsys.cpp"
#ifdef mprotect
#undef mprotect
#endif
#include <cstdio>

int main()
{
#if defined(OS_VM_ARENA)
        unsigned checks = 0;
#define CHECK(cond) do { if (!(cond)) { \
        fprintf(stderr, "line %d failed: %s\n", __LINE__, #cond); return 1; \
} ++checks; } while (0)
#if defined(OS_LINUX)
        void *brkBefore = sbrk(0);
#endif
        ULong n = 0;
        auto *lo = (unsigned char *) osAlloc(&n);
        CHECK(lo && n == 1);
        *lo = 17;
        size_t page = osArena.page;
        CHECK(page == (size_t) sysconf(_SC_PAGESIZE));
        CHECK(osArena.accessible == page && osArena.used == 1);
        osAllocAlignHint(16384);
        n = 16384;
        void *a = osAlloc(&n);
        CHECK(a && (uintptr_t) a % 16384 == 0);
        void *b = osAlloc(&n);
        CHECK((uintptr_t) b == (uintptr_t) a + n);
        auto *hi = (unsigned char *) osAlloc(&n);
        CHECK(hi);
        *hi = 23;
        osFree(b);
        osFree(a);
        osFree(a);
        osFree(hi + 1);
        n = 32768;
        CHECK(osAlloc(&n) == a && n == 32768);
        CHECK(*hi == 23 && *lo == 17);
        osFree(a);
        osFree(hi);
        CHECK(osArena.used == 1 && osArena.accessible == page && *lo == 17);
        osAllocAlignHint(0);
        n = ~0UL;
        CHECK(!osAlloc(&n) && n == 0 && osArena.used == 1);
        void *pieces[600];
        n = 1;
        for (void *&p : pieces) {
                p = osAlloc(&n);
                CHECK(p);
        }
        for (void *p : pieces) osFree(p);
        CHECK(osArena.used == 1);
#ifdef OS_ARENA_TEST_BYTES
        CHECK(osArena.reserved == OS_ARENA_TEST_BYTES);
        n = osArena.reserved;
        CHECK(!osAlloc(&n) && !n);
        n = osArena.reserved - 1;
        auto *all = (unsigned char *) osAlloc(&n);
        CHECK(all && osArena.accessible == osArena.reserved);
        all[n - 1] = 33;
        n = 1;
        CHECK(!osAlloc(&n) && !n && *lo == 17);
        /* Fail after revoking access to the first page of the free tail. */
        failProtection = true;
        osFree(all);
        CHECK(!failProtection);
        CHECK(*lo == 17 && osArena.accessible == page);
        n = page * 2;
        CHECK(osAlloc(&n) == all && *lo == 17);
        all[page] = 41;
        CHECK(all[page] == 41 && *lo == 17);
        osFree(all);
#endif
        osFree(lo);
        CHECK(!osArena.used && !osArena.accessible);
#if defined(OS_LINUX)
        CHECK(sbrk(0) == brkBefore);
#endif
        osAllocShow();
        printf("VM ARENA PASS %u\n", checks);
#else
        puts("VM ARENA SKIP legacy platform");
#endif
}
