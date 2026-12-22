/*****************************************************************************
 *
 * store1_t.c: Storage tests.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

/*
 *      Store1a -- Working of alloc/free.
 *      Store1b -- Timing  of alloc/free.
 *      Store1c -- Working of GC.
 *      Store1d -- Timing  of GC.
 */

#if !defined(TEST_STORE1) && !defined(TEST_ALL)

void testStore1a(void) { }
void testStore1b(void) { }
void testStore1c(void) { }
void testStore1d(void) { }

#else

#include "axlgen.h"
#include <stdint.h>

static unsigned long stoTestRandState = 1;
static long
stoTestRand(void)
{
        stoTestRandState = stoTestRandState * 1664525UL + 1013904223UL;
        return (long) (stoTestRandState & 0x7fffffffUL);
}

/*****************************************************************************
 *
 * :: Entry points
 *
 *****************************************************************************/

extern void stoTest(int niterations, int flags);

#define N_ITER          20
#define STOTEST_AUDIT   1
#define STOTEST_GC      2

static void
stoRepeatedMixedVerify(void **live, ULong *sizes, UByte *tags, int count)
{
        int   i, j;
        ULong k;
        for (i = 0; i < count; ++i) if (live[i]) {
                UByte *p = (UByte *)live[i];
                uintptr_t a = (uintptr_t)p;
                if (stoSize(p) < sizes[i] || a > UINTPTR_MAX - sizes[i]) {
                        fputs("Repeated mixed storage: invalid extent\n", stderr);
                        exit(EXIT_FAILURE);
                }
                for (k = 0; k < sizes[i]; ++k)
                        if (p[k] != (UByte)(tags[i] ^ (k & 255))) {
                                fputs("Repeated mixed storage: changed data\n", stderr);
                                exit(EXIT_FAILURE);
                        }
                for (j = 0; j < i; ++j) if (live[j]) {
                        uintptr_t b = (uintptr_t)live[j];
                        if (a < b + sizes[j] && b < a + sizes[i]) {
                                fputs("Repeated mixed storage: overlapping live allocations\n", stderr);
                                exit(EXIT_FAILURE);
                        }
                }
        }
}

static void
stoRepeatedMixed(void)
{
        enum { count = 128 };
        static const ULong requests[] = {0,    1,    31,   255,  256,   257,
                                         1048, 2072, 4120, 8416, 32792, 65536};
        void              *live[count] = {0};
        ULong              sizes[count] = {0};
        UByte              tags[count] = {0};
        ULong              state = 1, k;
        int                i, round;
        stoRootRegion(live, live + count);
        for (round = 0; round < 4096; ++round) {
                void *old;
                state = state * 1664525UL + 1013904223UL;
                i = (int) ((state >> 8) % count);
                old = live[i];
                live[i] = 0;
                if (old)
                        stoFree(old);
                sizes[i] = requests[(state >> 16) %
                                    (sizeof(requests) / sizeof(*requests))];
                tags[i] = (UByte) state;
                live[i] = stoAlloc(STO_SCALAR_CODE, sizes[i]);
                for (k = 0; k < sizes[i]; ++k)
                        ((UByte *) live[i])[k] = (UByte) (tags[i] ^ (k & 255));
                if (round % 97 == 0) {
                        stoGc();
                        stoRepeatedMixedVerify(live, sizes, tags, count);
                        stoAudit();
                }
        }
        /* Repeated equal requests create section tails before collection. */
        for (round = 0; round < 4096; ++round)
                (void) stoAlloc(STO_SCALAR_CODE, 4120);
        stoAudit();
        stoGc();
        stoRepeatedMixedVerify(live, sizes, tags, count);
        stoAudit();
        for (i = 0; i < count; ++i)
                if (live[i]) {
                        void *old = live[i];
                        live[i] = 0;
                        stoFree(old);
                }
        stoRemoveRootRegion(live, live + count);
        stoAudit();
        puts("Repeated mixed storage: OK");
}

void
testStore1a(void)
{
        printf("Test working of alloc/free.\n");
        stoTest(N_ITER, STOTEST_AUDIT);
        stoRepeatedMixed();
}


void
testStore1b(void)
{
        printf("Test timing  of alloc/free.\n");
        stoTest(5*N_ITER, int0);
}

void
testStore1c(void)
{
        printf("Test working of GC.\n");
        stoTest(N_ITER, STOTEST_GC | STOTEST_AUDIT);
}

void
testStore1d(void)
{
        printf("Test timing  of GC.\n");
        stoTest(5*N_ITER, STOTEST_GC);
}


/*****************************************************************************
 *
 * :: Test for small v. large heap.
 *
 *****************************************************************************/

static StoErrorFun h0;
static jmp_buf smallStoreCatch;

local MostAlignedType *
okStoHandler(int errnum)
{
        if (errnum == StoErr_OutOfMemory) longjmp(smallStoreCatch, 1);
        return h0(errnum);
}

local CBool
testIsSmallStore(void)
{
        void * p;
        CBool    b;

        h0 = stoSetHandler(okStoHandler);
        /* This diagnostic probe deliberately recovers; ordinary allocations
         * must not return NULL to constructors which immediately write them. */
        if (setjmp(smallStoreCatch)) b = true;
        else {
                p = (void *) stoAlloc(int0, 1000000);
                stoFree(p);
                b = false;
        }
        stoSetHandler(h0);

        return b;
}

/*****************************************************************************
 *
 * :: Parameters controlling the test.
 *
 *****************************************************************************/

static int N_ALLOC;     /* Number of pieces at high water mark. */
static int N_FREE;      /* Number of allocs to free. */
static int MIN_RG;      /* Smallest pieces in 0..regime[MIN_RG]-1. */
static int MAX_RG;      /* Largest  pieces in 0..regime[MAX_RG]-1. */


/*****************************************************************************
 *
 * :: Flag-controlled test actions.
 *
 *****************************************************************************/

void
stoTestSay(String kind, long requested, long owned, int flags)
{
        CBool    dogc = flags & STOTEST_GC, doaudit = flags & STOTEST_AUDIT;

        (void) requested;
        (void) owned;
        printf("%s mark:", kind);
        if (doaudit) {
                printf(" audit");
                stoAudit();
        }
        if (dogc) {
                printf(" gc");
                stoGc();
        }
        if (doaudit && dogc) {
                printf(" audit");
                stoAudit();
        }
        printf("\n");
}

#define stoWash(flag,a,n) \
        { if (flag) memlset ((a)[n].piece, (n) % 100, (a)[n].size); }
#define stoCheckWash(flag,a,n) \
        { if (flag) memltest((a)[n].piece, (n) % 100, (a)[n].size); }



/*****************************************************************************
 *
 * :: Test driver.
 *
 *****************************************************************************/

/*
 *      For each test do:
 *      1. Allocate an array of pieces of random graded size.
 *      2. Free or crush a random subset of them.
 *      3. Repeat.
 */

void
stoTest(int niter, int flags)
{
        void *   p;
        Millisec  t = osCpuTime();
        long      requested=0, nallocs=0, nfrees=0, owned0=stoBytesAlloc ;
        long      i, j, k, n, n0, sz;
        CBool      dogc = flags & STOTEST_GC, doaudit = flags & STOTEST_AUDIT;

        long      *regime;
        long      *freeSlot;
        struct pc {
                long    size;
                void * piece;
        } *alloc;

        if (testIsSmallStore()) {
                N_ALLOC =     100;
                N_FREE  =      50;
                MIN_RG  =       1;
                MAX_RG  =       3;
        }
        else {
                N_ALLOC =    1000;
                N_FREE  =     500;
                MIN_RG  =       1;
                MAX_RG  =       4;
        }

        alloc    = (struct pc *)stoAlloc(int0,N_ALLOC    * sizeof(*alloc));
        freeSlot = (long *)     stoAlloc(int0,N_FREE     * sizeof(*freeSlot));
        regime   = (long *)     stoAlloc(int0,(MAX_RG+1) * sizeof(*regime));

        regime[0] = 1; for (i = 1; i <= MAX_RG; i++) regime[i] = 10*regime[i-1];

        /*
         * Setup initial low-water mark with first part of array full,
         * and second part free.
         */
        for (i = 0; i < N_ALLOC - N_FREE; i++) {
                sz = stoTestRand();
                sz = sz % regime[sz % (MAX_RG - MIN_RG + 1) + MIN_RG];
                if (sz == 0) sz = 1;
                p  = (void *) stoAlloc(int0, sz);

                alloc[i].size  = sz;
                alloc[i].piece = p;
                stoWash(doaudit, alloc, i);
                requested      += sz;
                nallocs++;
        }
        for (i = 0; i < N_FREE; i++) {
                k = N_ALLOC - N_FREE + i;
                freeSlot[i] = k;
                alloc[k].piece = 0;
        }

        for (i = 0; i < niter; i++) {
                /*
                 * First alloc available slots, then free randomly.
                 */
                for (j = 0; j < N_FREE; j++) {
                        sz = stoTestRand();
                        sz = sz % regime[sz % (MAX_RG - MIN_RG + 1) + MIN_RG];
                if (sz == 0) sz = 1;
                        p  = (void *) stoAlloc(int0, sz);

                        n  = freeSlot[j];
                        alloc[n].size  = sz;
                        alloc[n].piece = p;
                        stoWash(doaudit, alloc, n);
                        requested      += sz;
                        nallocs++;
                }
                stoTestSay("Hi", requested, stoBytesOwn-owned0, flags);

                for (j = 0; j < N_FREE; j++) {
                        n = n0 = stoTestRand() % N_ALLOC;

                        /* Look for next full slot if already free. */
                        if (!alloc[n].piece) {
                                for (n++; n < N_ALLOC; n++)
                                        if (alloc[n].piece) goto gotcha;
                                for (n=0; n < n0; n++)
                                        if (alloc[n].piece) goto gotcha;
                                printf("Can't find any pieces??\n");
                                exitFailure();
                        }
                gotcha:
                        stoCheckWash(doaudit, alloc, n);
                        if (!dogc) stoFree(alloc[n].piece);
                        alloc[n].piece = 0;
                        requested      -= alloc[n].size;
                        freeSlot[j]    = n;
                        nfrees++;
                }
                stoTestSay("Lo", requested, stoBytesOwn-owned0, flags);
        }
        for (i = 0; i < N_ALLOC; i++)
                if (alloc[i].piece) {
                        stoCheckWash(doaudit, alloc, i);
                        stoFree(alloc[i].piece);
                        requested -= alloc[i].size;
                        nfrees++;
                }
        stoTestSay("Lo", requested, stoBytesOwn-owned0, flags);

        (void) t;
        stoFree((void *) alloc);
        stoFree((void *) freeSlot);
        stoFree((void *) regime);

        printf("Storage workload: OK\n");
}

#endif
