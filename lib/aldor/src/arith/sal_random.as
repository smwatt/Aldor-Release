----------------------------- sal_random.as -------------------------------
--
-- This file provides random number generators
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;

extend MachineInteger: with {} == add {
	random():% == randomInteger()$RandomNumberGenerator;
	-- TEMPORARY: BUG1220, random(n) bound early to never!
	random(n:Z):% == random();
}


-- Historical documentation: RandomNumberGenerator: Manuel Bronstein; 15/10/98; moved from
-- sumit to salli and adapted.
-- Historical documentation: RandomNumberGenerator: Manuel Bronstein; 9/02/2000; added
-- 32-bit generators.
+++: Independent pseudo-random number generators.
RandomNumberGenerator: with {
	+++: Produces the next pseudo-random integer from the generator.
	apply: % -> Z;
	+++: Iterates indefinitely over pseudo-random integers. The following example counts
	+++: attempts until a multiple of $10$ is generated.
	+++:
	+++: ~~~aldor
	+++: multiple10():MachineInteger == {
	+++:     r := randomGenerator();
	+++:     for n in r for tries in 1.. repeat {
	+++: 		zero?(n rem 10) => return tries;
	+++:     }
	+++:     never;
	+++: }
	+++: ~~~
	generator: % -> Generator Z;
	+++: Returns the largest integer this generator can produce.
	max: % -> Z;
	+++: Returns the smallest integer this generator can produce.
	min: % -> Z;
	+++: The number of independent predefined generators.
	numberOfGenerators: Z;
	+++: Returns predefined generator $n$, allowing independent random-number sources.
	randomGenerator: (n:Z == 0) -> %;
	+++: Returns predefined generator $n$, scaled to generate integers between the two
	+++: bounds inclusively.
	randomGenerator: (Z, Z, n:Z == 0) -> %;
	+++: Produces a pseudo-random integer.
	randomInteger: () -> Z;
	+++: Sets the seed to $s$ and returns it. A nonzero seed permits a reproducible
	+++: sequence. An unseeded generator initializes itself from the system clock when first
	+++: used; seed $0$ instead produces an infinite sequence of zeros.
	seed: (%, Z) -> Z;
} == add {
	Rep == Record(modulus:Z, multiplier:Z, last:Z, min:Z, sz:Z);

	local b64?:Boolean == { import from Z; bytes = 8 }

	-- last = -1 indicates unitialized yet, so use time for seed
	-- The 32-bit moduli and multipliers are taken from:
	--  Fishman & Moore, An exhaustive analysis of multiplicative
	--         congruential random number generators with modulus 2^31 - 1,
	--         SIAM J.Sci.Stat.Computation 7 (1986), 24-45. 
	-- The 64-bit moduli and multipliers are taken from:
	-- Krian & Goyal, Random number generation and testing,
	--                MTN 1, No.1, Spring 1994, 32-37.

	-- TEMPORARY: BAD CONSTANTS IN FOAM-FILE (BUG 1316)
	local mod64():Z == {
		n := bytes;
		m := n quo 2;
		shift(465, 31+n-m-m) + 1420103669;	-- 999999999989
	}
	local mult640():Z == {
		n := bytes;
		m := n quo 2;
		shift(199, 31+n-m-m) + 70423129;	-- 427419669081
	}
	local mult641():Z == {
		n := bytes;
		m := n quo 2;
		shift(347, 31+n-m-m) + 403211568;	-- 745580037424
	}

	local rand0:% == {
		import from Rep, Z;
		-- TEMPORARY: BAD CONSTANTS IN FOAM-FILE (BUG 1316)
		-- b64? =>per [999999999989, 427419669081, -1, 0, 999999999989];
		b64? => per [mod64(), mult640(), -1, 0, mod64()];
		per [2147483647, 950706376, -1, 0, 2147483647];
	}

	local rand1:% == {
		import from Rep, Z;
		-- TEMPORARY: BAD CONSTANTS IN FOAM-FILE (BUG 1316)
		-- b64? =>per [999999999989, 745580037424, -1, 0, 999999999989];
		b64? => per [mod64(), mult641(), -1, 0, mod64()];
		per [2147483647, 62089911, -1, 0, 2147483647];
	}

	numberOfGenerators:Z		== 2;
	randomGenerator(n:Z):%		== { odd? n => rand1; rand0; }
	randomInteger():Z		== rand0();
	seed(r:%, n:Z):Z		== setlast!(r, abs n);
	min(r:%):Z			== { import from Rep; rep(r).min; }
	max(r:%):Z			== min(r) + prev size r;
	local last(r:%):Z		== { import from Rep; rep(r).last; }
	local mult(r:%):Z		== { import from Rep; rep(r).multiplier}
	local modulus(r:%):Z		== { import from Rep; rep(r).modulus; }
	local size(r:%):Z		== { import from Rep; rep(r).sz; }
	local setlast!(r:%, n:Z):Z	== { import from Rep; rep(r).last := n }
	local seeded?(r:%):Boolean	== { import from Z; last(r) >= 0; }
	generator(r:%):Generator Z	== generate { repeat yield r(); }

	apply(r:%):Z == {
		import { randomSeed: () -> Z } from Foreign C;
		x := { seeded? r => last r; abs randomSeed() }
		setlast!(r, mod_*(mult r, x, modulus r));
		min(r) + (last(r) rem size(r));
	}

	randomGenerator(a:Z, b:Z, n:Z):% == {
		import from Rep;
		r := rep randomGenerator n;
		per [r.modulus, r.multiplier, r.last, a, next(b - a)];
	}
}

#if ALDORTEST
---------------------- test sal_random.as --------------------------
#include "aldor"
#include "aldortest"

macro I == MachineInteger;

local random():Boolean == { import from I; random 100; }

local random(m:I):Boolean == {
	import from Array I, RandomNumberGenerator;
	r := randomGenerator();
	seed(r, 1);
	a := new(m, 0);
	for n in r for i in 0..prev m repeat a.i := n;
	seed(r, 1);
	for i in 0..prev m repeat { a.i ~= r() => return false; }
	true;
}

stderr << "Testing sal__random..." << newline;
aldorTest("random", random);
stderr << newline;
#endif

