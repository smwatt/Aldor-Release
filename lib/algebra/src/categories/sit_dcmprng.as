------------------------------ sit_dcmprng.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: DecomposableRing: Manuel Bronstein; 17/2/2000; created.
+++: Commutative rings whose elements can sometimes be decomposed into products (not to
+++: be confused with true factorization).
define DecomposableRing: Category == CommutativeRing with {
	+++: Returns true if $x$ can be proven to be irreducible, false if either $x$ is
	+++: reducible or the proof of irreducibility cannot be obtained quickly enough.
	+++:
	+++: This function is not meant to use factorization or catch all irreducible elements,
	+++: even when those functionalities are available. It is however meant to be efficient.
	+++:
	+++: $x$ denotes a ring element.
	provablyIrreducible?: % -> Boolean;
	+++: Returns $[x_1,…,x_n]$ such that each $x_i$ divides $x$ exactly.
	+++:
	+++: This function is not meant to use factorization or return a complete decomposition,
	+++: even when those functionalities are available. It is however meant to be efficient.
	+++:
	+++: Arguments: $x$: a ring element.
	someFactors: % -> List %;
	default {
		someFactors(x:%):List %			== [x];
		provablyIrreducible?(x:%):Boolean	== false;
	}
}
