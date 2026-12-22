/* Copyright (C) 2026 Stephen M. Watt.
 * See legal/LICENSE in the Aldor distribution for licensing terms.
 * Test-only instrumentation is compiled out of the production runtime.
 */
#include <errno.h>
#include <limits.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include "foam_c.h"

#ifndef ALDOR_SPILL_TESTING
#error This driver requires the instrumented production spill implementation
#endif

static unsigned passed, failed;
static void check(const char *name, int ok)
{
        printf("%s: %s\n", name, ok ? "PASS" : "FAIL");
        if (ok) ++passed; else ++failed;
}
static FiSpillTestStats stats(void)
{
        FiSpillTestStats s;
        fiMustTailSpillTestGetStats(&s);
        return s;
}
static void low(unsigned count, unsigned long demand)
{
        while (count--) fiMustTailPrepareExtraBuffer(demand);
}
static void reset(void) { fiMustTailSpillTestReset(); }

static pthread_mutex_t rendezvous = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t ready_condition = PTHREAD_COND_INITIALIZER;
static unsigned ready;
struct thread_case { unsigned index; int ok; uintptr_t pointer; };
static void *thread_policy(void *context)
{
        struct thread_case *c = (struct thread_case *)context;
        FiSpillTestStats s;
        reset();
        fiMustTailPrepareExtraBuffer(c->index ? 513 : 200);
        low(c->index ? 31 : 7, 101);
        pthread_mutex_lock(&rendezvous);
        ++ready;
        pthread_cond_broadcast(&ready_condition);
        while (ready != 2) pthread_cond_wait(&ready_condition, &rendezvous);
        pthread_mutex_unlock(&rendezvous);
        s = stats();
        c->pointer = (uintptr_t)fiThreadState.exceptionalBuffer;
        c->ok = s.capacity == (c->index ? 1024UL : 256UL) &&
                s.lowDemandCount == (c->index ? 31UL : 7UL);
        reset();
        return NULL;
}
static void thread_cases(void)
{
        pthread_t threads[2];
        struct thread_case cases[2] = {{0, 0, 0}, {1, 0, 0}};
        FiSpillTestStats before = stats(), after;
        uintptr_t pointer = (uintptr_t)fiThreadState.exceptionalBuffer;
        unsigned i;
        ready = 0;
        for (i = 0; i < 2; ++i)
                if (pthread_create(&threads[i], NULL, thread_policy, &cases[i]))
                        _exit(81); /* Avoid blocking the other worker forever. */
        for (i = 0; i < 2; ++i) pthread_join(threads[i], NULL);
        after = stats();
        check("native-thread-policy-isolation", cases[0].ok && cases[1].ok);
        check("native-thread-allocation-isolation", cases[0].pointer != cases[1].pointer);
        check("native-main-state-preserved", after.capacity == before.capacity &&
              after.lowDemandCount == before.lowDemandCount &&
              after.allocations == before.allocations &&
              (uintptr_t)fiThreadState.exceptionalBuffer == pointer);
}

struct failure_record {
        unsigned long capacity, h, attempts;
        uintptr_t pointer;
};
static int abort_pipe;
static void record_abort(int sig)
{
        FiSpillTestStats s = stats();
        struct failure_record r = {
                s.capacity, s.lowDemandCount, s.allocationAttempts,
                (uintptr_t)fiThreadState.exceptionalBuffer
        };
        (void)sig;
        if (write(abort_pipe, &r, sizeof(r)) != (ssize_t)sizeof(r)) _exit(78);
        _exit(77);
}
static void failure_case(const char *name, unsigned long demand,
                         int allocation_failure, int shrink)
{
        int p[2], status = 0;
        pid_t child, waited;
        struct failure_record got;
        size_t count = 0;
        FiSpillTestStats before;
        uintptr_t pointer;
        reset();
        fiMustTailPrepareExtraBuffer(200);
        low(shrink ? 31 : 7, 101);
        before = stats();
        pointer = (uintptr_t)fiThreadState.exceptionalBuffer;
        if (pipe(p) != 0) { check(name, 0); return; }
        fflush(stdout);
        child = fork();
        if (child == 0) {
                struct sigaction action;
                close(p[0]);
                abort_pipe = p[1];
                memset(&action, 0, sizeof(action));
                action.sa_handler = record_abort;
                sigemptyset(&action.sa_mask);
                if (sigaction(SIGABRT, &action, NULL) != 0) _exit(79);
                if (allocation_failure) fiMustTailSpillTestFailNextAllocation();
                fiMustTailPrepareExtraBuffer(demand);
                _exit(80); /* The requested failure must not return. */
        }
        close(p[1]);
        if (child < 0) { close(p[0]); check(name, 0); return; }
        while (count < sizeof(got)) {
                ssize_t n = read(p[0], (char *)&got + count, sizeof(got)-count);
                if (n < 0 && errno == EINTR) continue;
                if (n <= 0) break;
                count += (size_t)n;
        }
        close(p[0]);
        do { waited = waitpid(child, &status, 0); }
        while (waited < 0 && errno == EINTR);
        check(name, waited == child && count == sizeof(got) && WIFEXITED(status) &&
              WEXITSTATUS(status) == 77 && got.capacity == before.capacity &&
              got.h == before.lowDemandCount && got.pointer == pointer &&
              got.attempts == before.allocationAttempts + (allocation_failure != 0));
}

int main(int argc, char **argv)
{
        unsigned i;
        FiSpillTestStats s, before;
        FiWord **ref;
        FiWord saved[200];
        uintptr_t old;
        int unsafe = argc == 2 && strcmp(argv[1], "--no-restore-mutant") == 0;
        check("F-100", FI_GENERIC_TRANSFER_WORDS == 100);
        check("H-32", FI_GENERIC_SPILL_SHRINK_INTERVAL == 32);
        check("minimum-128", FI_GENERIC_SPILL_MIN_WORDS == 128);
        reset();
        for (i = 0; i <= 100; ++i) fiMustTailPrepareExtraBuffer(i);
        s = stats();
        check("fixed-requests-no-allocation", !s.allocations && !s.allocationAttempts);
        check("fixed-requests-no-policy-state", !s.capacity && !s.lowDemandCount);
        fiMustTailPrepareExtraBuffer(101);
        s = stats();
        check("F-plus-one-extra", s.capacity == 128 && s.allocations == 1 && s.growths == 1);
        fiMustTailPrepareExtraBuffer(128);
        check("S-equals-C-no-growth", stats().allocations == 1);
        fiMustTailPrepareExtraBuffer(129);
        s = stats();
        check("S-greater-C-geometric-growth", s.capacity == 256 && s.growths == 2 && !s.lowDemandCount);
        low(31, 101);
        s = stats();
        check("H-minus-one", s.capacity == 256 && s.lowDemandCount == 31 && !s.shrinks);
        fiMustTailPrepareExtraBuffer(101);
        s = stats();
        check("H-one-halving", s.capacity == 128 && !s.lowDemandCount && s.shrinks == 1);
        low(96, 101);
        s = stats();
        check("floor-no-further-halving", s.capacity == 128 && !s.lowDemandCount && s.shrinks == 1);

        reset();
        fiMustTailPrepareExtraBuffer(200);
        low(7, 101);
        fiMustTailPrepareExtraBuffer(128);
        check("exact-half-qualifies", stats().lowDemandCount == 8);
        fiMustTailPrepareExtraBuffer(129);
        check("above-half-resets", stats().lowDemandCount == 0);
        low(31, 101);
        check("reset-requires-new-H", stats().capacity == 256);
        fiMustTailPrepareExtraBuffer(101);
        check("new-H-shrinks", stats().capacity == 128);

        reset();
        fiMustTailPrepareExtraBuffer(300);
        low(12, 101);
        fiMustTailPrepareExtraBuffer(513);
        s = stats();
        check("growth-resets-qualification", s.capacity == 1024 && !s.lowDemandCount);
        low(32, 400);
        check("first-gradual-halving", stats().capacity == 512 && stats().shrinks == 1);
        fiMustTailPrepareExtraBuffer(400);
        check("no-immediate-second-halving", stats().capacity == 512 && !stats().lowDemandCount);
        low(32, 200);
        check("second-gradual-halving", stats().capacity == 256 && stats().shrinks == 2);
        low(32, 101);
        s = stats();
        check("third-gradual-halving", s.capacity == 128 && s.shrinks == 3 && s.peakCapacity == 1024);

        reset();
        fiMustTailPrepareExtraBuffer(300);
        for (i = 0; i < 96; ++i) {
                fiMustTailPrepareExtraBuffer(200);
                fiMustTailPrepareExtraBuffer(300);
        }
        s = stats();
        check("alternating-no-oscillation", s.capacity == 512 && s.growths == 1 && !s.shrinks && !s.lowDemandCount);

        reset();
        fiMustTailPrepareExtraBuffer(200);
        for (i = 0; i < 32; ++i) {
                fiMustTailPrepareExtraBuffer(101);
                before = stats();
                fiMustTailPrepareExtraBuffer(0);
                fiMustTailPrepareExtraBuffer(100);
                s = stats();
                check("intervening-fixed-preserves-counter", s.lowDemandCount == before.lowDemandCount);
                check("intervening-fixed-preserves-capacity", s.capacity == before.capacity && s.allocations == before.allocations);
        }
        check("fixed-calls-do-not-break-H", stats().capacity == 128 && stats().shrinks == 1);

        reset();
        fiMustTailSpillTestForceMovingAllocation(1);
        ref = fiMustTailExtraBufferRef();
        fiMustTailPrepareExtraBuffer(200);
        old = (uintptr_t)*ref;
        for (i = 0; i < 200; ++i) {
                (*ref)[i] = (FiWord)i * 17 + 3;
                saved[i] = (*ref)[i]; /* No spill contents live across prepare. */
        }
        fiMustTailPrepareExtraBuffer(513);
        check("stable-pointer-to-pointer", ref == fiMustTailExtraBufferRef());
        check("growth-can-relocate", (uintptr_t)*ref != old && stats().capacity == 1024);
        for (i = 0; i < 200; ++i) (*ref)[i] = saved[i];
        check("copy-out-survives-relocation", (*ref)[199] == (FiWord)199 * 17 + 3);
        old = (uintptr_t)*ref;
        low(32, 101);
        check("shrink-can-relocate", (uintptr_t)*ref != old && stats().capacity == 512);

        reset();
        fiMustTailPrepareExtraBuffer(200); /* max(200 argument, 200 result) */
        check("max-not-sum-capacity", stats().capacity == 256);
        for (i = 0; i < 200; ++i) saved[i] = (FiWord)i + 23;
        /* A small-signature child can transitively execute these extra calls.
         * The old grow-only protocol cannot expose this new shrink hazard. */
        low(32, 101);
        check("nested-shrink-exposes-return-shortfall", stats().capacity == 128);
        if (unsafe) {
                if (stats().capacity < 200) {
                        puts("unsafe publication rejected before out-of-bounds write");
                        return 42;
                }
                return 43;
        }
        /* Return publication restores capacity after nested calls finish. */
        fiMustTailEnsureExceptionalBuffer(200);
        check("grow-only-restoration", stats().capacity == 256 && !stats().lowDemandCount);
        ref = fiMustTailExtraBufferRef();
        for (i = 0; i < 200; ++i) (*ref)[i] = saved[i];
        check("large-results-after-stable-copy", (*ref)[0] == 23 && (*ref)[199] == 222);
        fiMustTailPrepareExtraBuffer(4096);
        check("very-large-capacity", stats().capacity == 4096);
        for (i = 0; i < 4096; ++i) (*ref)[i] = i + 1;
        check("very-large-transport-values", (*ref)[0] == 1 && (*ref)[4095] == 4096);
        reset();
        fiMustTailPrepareExtraBuffer(300);
        low(7, 101);
        check("return-before-growth-h-seven", stats().lowDemandCount == 7);
        fiMustTailEnsureExceptionalBuffer(513);
        check("return-growth-preserves-h", stats().capacity == 1024 && stats().lowDemandCount == 7);
        before = stats();
        fiMustTailEnsureExceptionalBuffer(513);
        check("return-reuse-preserves-h", stats().lowDemandCount == 7 && stats().allocations == before.allocations);
        fiMustTailPrepareExtraBuffer(101);
        check("return-does-not-break-extra-sequence", stats().lowDemandCount == 8);
        fiMustTailPrepareExtraBuffer(1025);
        check("caller-growth-still-resets-h", stats().capacity == 2048 && !stats().lowDemandCount);
        thread_cases();

        failure_case("growth-allocation-failure-keeps-metadata", 513, 1, 0);
        failure_case("shrink-allocation-failure-keeps-metadata", 101, 1, 1);
        failure_case("word-count-overflow-no-allocation", ULONG_MAX, 0, 0);
        failure_case("rounding-overflow-no-allocation", ULONG_MAX / sizeof(FiWord), 0, 0);
        reset();
        printf("Spill manager: %u PASS / %u FAIL / 0 SKIP\n", passed, failed);
        return failed != 0;
}
