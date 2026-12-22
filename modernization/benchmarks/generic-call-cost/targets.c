#include "foam_c.h"

extern FI_THREAD_LOCAL FiThreadState fiThreadState;

static volatile FiWord zeroCounter;

__attribute__((noinline)) void
targetResetZero(void)
{
	zeroCounter = 0;
}

__attribute__((noinline)) FiWord
target0(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
	(void) env; (void) a0; (void) a1; (void) a2;
	return ++zeroCounter;
}

__attribute__((noinline)) FiWord
target1(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
	(void) env; (void) a1; (void) a2;
	return a0 * 3 + 7;
}

__attribute__((noinline)) FiWord
target2(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
	(void) env; (void) a2;
	return a0 + a1 * 3;
}

__attribute__((noinline)) FiWord
target3(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
	(void) env;
	return a0 + a1 * 3 + a2 * 5;
}

__attribute__((noinline)) FiWord
target4(FiEnv env, FiWord a0, FiWord a1, FiWord a2)
{
	(void) env;
	return a0 + a1 * 3 + a2 * 5 + fiThreadState.argBuffer[0] * 7;
}

/* Correct legacy typed entries used to validate the checked fallback. */
__attribute__((noinline)) FiWord legacy0(FiEnv env)
{
	return target0(env, 0, 0, 0);
}

__attribute__((noinline)) FiWord legacy1(FiEnv env, FiWord a0)
{
	return target1(env, a0, a0, a0);
}

__attribute__((noinline)) FiWord legacy2(FiEnv env, FiWord a0, FiWord a1)
{
	return target2(env, a0, a1, a1);
}

__attribute__((noinline)) FiWord legacy3(FiEnv env, FiWord a0, FiWord a1,
	                                     FiWord a2)
{
	return target3(env, a0, a1, a2);
}

__attribute__((noinline)) FiWord legacy4(FiEnv env, FiWord a0, FiWord a1,
	                                     FiWord a2, FiWord a3)
{
	fiThreadState.argBuffer[0] = a3;
	return target4(env, a0, a1, a2);
}
