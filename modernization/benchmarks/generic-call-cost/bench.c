#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "foam_c.h"

#define ITERATIONS 2000000UL
#define TRIALS 15

FI_THREAD_LOCAL FiThreadState fiThreadState;

extern FiWord target0(FiEnv, FiWord, FiWord, FiWord);
extern FiWord target1(FiEnv, FiWord, FiWord, FiWord);
extern FiWord target2(FiEnv, FiWord, FiWord, FiWord);
extern FiWord target3(FiEnv, FiWord, FiWord, FiWord);
extern FiWord target4(FiEnv, FiWord, FiWord, FiWord);
extern FiWord legacy1(FiEnv, FiWord);
extern FiWord legacy0(FiEnv);
extern FiWord legacy2(FiEnv, FiWord, FiWord);
extern FiWord legacy3(FiEnv, FiWord, FiWord, FiWord);
extern FiWord legacy4(FiEnv, FiWord, FiWord, FiWord, FiWord);
extern void targetResetZero(void);

static struct _FiEnv nullEnv;
static struct _FiProg programs[5];
static struct _FiClos closures[5];
static struct _FiProg legacyProgram;
static struct _FiClos legacyClosure;

/* This is the generated-C arity-four adapter: call sites publish overflow
 * words before this expression, and legacy closures keep their typed path. */
#define fiCallUniform3_4(t,fn,a0,a1,a2,a3) \
	((fn)->prog->fcall ? (t)fiCallUniform3(FiWord,fn,a0,a1,a2) : \
	 fiCall_4(t,fn,a0,a1,a2,a3))

typedef uint64_t (*Runner)(FiClos, unsigned long);

#define DEFINE_LOOP0(name, call) \
__attribute__((noinline)) static uint64_t name(FiClos c, unsigned long n) { \
	uint64_t sum = 0; unsigned long i; \
	for (i = 1; i <= n; ++i) sum += (uint64_t)(call); \
	return sum; }
#define DEFINE_LOOP1(name, call) \
__attribute__((noinline)) static uint64_t name(FiClos c, unsigned long n) { \
	uint64_t sum = 0; unsigned long i; FiWord a = 0; \
	for (i = 1; i <= n; ++i) { a = (FiWord)i; sum += (uint64_t)(call); } \
	return sum; }
#define DEFINE_LOOP2(name, call) \
__attribute__((noinline)) static uint64_t name(FiClos c, unsigned long n) { \
	uint64_t sum = 0; unsigned long i; FiWord a = 0, b = 0; \
	for (i = 1; i <= n; ++i) { a = (FiWord)i; b = a + 1; sum += (uint64_t)(call); } \
	return sum; }
#define DEFINE_LOOP3(name, call) \
__attribute__((noinline)) static uint64_t name(FiClos c, unsigned long n) { \
	uint64_t sum = 0; unsigned long i; FiWord a = 0, b = 0, d = 0; \
	for (i = 1; i <= n; ++i) { a = (FiWord)i; b = a + 1; d = a + 2; sum += (uint64_t)(call); } \
	return sum; }
#define DEFINE_LOOP4(name, call) \
__attribute__((noinline)) static uint64_t name(FiClos c, unsigned long n) { \
	uint64_t sum = 0; unsigned long i; FiWord a = 0, b = 0, d = 0, e = 0; \
	for (i = 1; i <= n; ++i) { a = (FiWord)i; b = a + 1; d = a + 2; e = a + 3; \
		fiThreadState.argBuffer[0] = e; sum += (uint64_t)(call); } \
	return sum; }

/* Direct, unchecked-indirect and production checked-indirect call paths. */
DEFINE_LOOP0(d0, target0(c->env, 0, 0, 0))
DEFINE_LOOP0(u0, ((FiGenericEntry)c->prog->fcall)(c->env, 0, 0, 0))
DEFINE_LOOP0(k0, fiCallUniform3_0(FiWord, c, 0, 0, 0))
DEFINE_LOOP1(d1, target1(c->env, a, a, a))
DEFINE_LOOP1(u1, ((FiGenericEntry)c->prog->fcall)(c->env, a, a, a))
DEFINE_LOOP1(k1, fiCallUniform3_1(FiWord, c, a, a, a))
DEFINE_LOOP2(d2, target2(c->env, a, b, b))
DEFINE_LOOP2(u2, ((FiGenericEntry)c->prog->fcall)(c->env, a, b, b))
DEFINE_LOOP2(k2, fiCallUniform3_2(FiWord, c, a, b, b))
DEFINE_LOOP3(d3, target3(c->env, a, b, d))
DEFINE_LOOP3(u3, ((FiGenericEntry)c->prog->fcall)(c->env, a, b, d))
DEFINE_LOOP3(k3, fiCallUniform3_3(FiWord, c, a, b, d))
DEFINE_LOOP4(d4, target4(c->env, a, b, d))
DEFINE_LOOP4(u4, ((FiGenericEntry)c->prog->fcall)(c->env, a, b, d))
DEFINE_LOOP4(k4, fiCallUniform3_4(FiWord, c, a, b, d, e))

static Runner runners[5][3] = {
	{ d0, u0, k0 }, { d1, u1, k1 }, { d2, u2, k2 },
	{ d3, u3, k3 }, { d4, u4, k4 }
};

static uint64_t
checksumExpected(unsigned arity, unsigned long n)
{
	uint64_t sum = 0;
	unsigned long i;
	for (i = 1; i <= n; ++i) {
		uint64_t a = i, b = a + 1, d = a + 2, e = a + 3;
		switch (arity) {
		case 0: sum += i; break;
		case 1: sum += a * 3 + 7; break;
		case 2: sum += a + b * 3; break;
		case 3: sum += a + b * 3 + d * 5; break;
		default: sum += a + b * 3 + d * 5 + e * 7; break;
		}
	}
	return sum;
}

static unsigned long
elapsedNs(clock_t start, clock_t end)
{
	return (unsigned long)(((uint64_t)(end - start) * UINT64_C(1000000000)) /
	                       (uint64_t)CLOCKS_PER_SEC);
}

int
main(void)
{
	FiFun uniform[5] = {
		(FiFun)target0, (FiFun)target1, (FiFun)target2,
		(FiFun)target3, (FiFun)target4
	};
	FiFun legacy[5] = {
		(FiFun)legacy0, (FiFun)legacy1, (FiFun)legacy2,
		(FiFun)legacy3, (FiFun)legacy4
	};
	Runner r;
	unsigned arity, trial, path;
	unsigned order[3] = { 0, 1, 2 };
	uint64_t expected, value;
	clock_t start, end;
	unsigned round;

	for (arity = 0; arity < 5; ++arity) {
		programs[arity].fun = legacy[arity];
		programs[arity].fcall = uniform[arity];
		closures[arity].env = &nullEnv;
		closures[arity].prog = &programs[arity];
	}
	legacyProgram.fun = (FiFun)legacy1;
	legacyProgram.fcall = 0;
	legacyClosure.env = &nullEnv;
	legacyClosure.prog = &legacyProgram;

	/* Exercise the exact checked compatibility fallback on a legacy closure. */
	if (fiCallUniform3_1(FiWord, &legacyClosure, 14, 14, 14) != 49) {
		fputs("legacy typed fallback failed\n", stderr);
		return 2;
	}
	puts("legacy_fallback,arity=1,result=49,pass");

	/* Balanced rotation: every path appears first/middle/last across rounds. */
	for (round = 0; round < TRIALS; ++round) {
		order[0] = round % 3;
		order[1] = (round + 1) % 3;
		order[2] = (round + 2) % 3;
		for (arity = 0; arity < 5; ++arity) {
			expected = checksumExpected(arity, ITERATIONS);
			for (path = 0; path < 3; ++path) {
				unsigned selected = order[path];
				if (arity == 0) targetResetZero();
				start = clock();
				value = runners[arity][selected](&closures[arity], ITERATIONS);
				end = clock();
				if (value != expected) {
					fprintf(stderr, "checksum failure a=%u path=%u got=%" PRIu64 " expected=%" PRIu64 "\n",
					        arity, selected, value, expected);
					return 3;
				}
				printf("%u,%u,%u,%lu,%" PRIu64 "\n", round, arity, selected,
				       elapsedNs(start, end), value);
			}
		}
	}
	return 0;
}
