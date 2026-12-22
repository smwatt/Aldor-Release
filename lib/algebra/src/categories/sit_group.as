------------------------------ sit_group.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: Group: Manuel Bronstein; 24/3/99; created.
+++: Groups, not necessarily commutative.
define Group: Category == Monoid with {
	+++: Returns $x y^{-1}$.
	+++:
	+++: $x,y$ denote elements of the group.
	/: (%, %) -> %;
	+++: Returns $x^{-1}$.
	+++:
	+++: $x$ denotes an element of the group.
	inv: % -> %;
	default (x:%) / (y:%):% == x * inv y;
}
