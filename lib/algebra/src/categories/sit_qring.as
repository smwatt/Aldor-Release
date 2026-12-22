------------------------------- sit_qring.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1997
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: RittRing: Manuel Bronstein; 17/12/97; created.
+++: Rings of characteristic 0 in which all nonzero integers are invertible. The center
+++: of such a ring contains an isomorphic image of the rational numbers.
define RittRing: Category == CharacteristicZero with {
	+++: Returns $x/n$ as an element of the ring.
	+++:
	+++: $n$ denotes a nonzero integer.
	/: (%, Integer) -> %;
	+++: Returns $1/n$ as an element of the ring.
	+++:
	+++: $n$ denotes a nonzero integer.
	inv: Integer -> %;
	default {
		(x:%) / (n:Integer):% == x * inv n;
		if % has Field then { inv(n:Integer):% == inv(n::%) }
	}
}
