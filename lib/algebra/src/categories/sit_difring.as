----------------------------- sit_difring.as ----------------------------------
--
-- Differential rings
--
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: DifferentialRing: Manuel Bronstein; 21/12/94; created.
+++: Commutative differential rings.
define DifferentialRing: Category == CommutativeRing with {
	+++: Returns the derivation of the ring.
	+++:
	+++: See differentiate(DifferentialRing).
	derivation: Derivation %;
	+++: Returns $x\prime$, the derivative of the argument.
	+++:
	+++: See derivation(DifferentialRing).
	differentiate: % -> %;
	+++: Returns $x^{(n)}$, the $n$-th derivative of the argument.
	differentiate: (%, Integer) -> %;
	default {
		derivation:Derivation % ==
			derivation((r:%):% +-> differentiate r);

		differentiate(x:%, n:Integer):% == {
			import from Derivation %;
			assert(n >= 0);
			apply(derivation, x, n);
		}
	}
}

