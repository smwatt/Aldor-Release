----------------------------- sit_freelc.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 2001
-----------------------------------------------------------------------------

#include "algebra"

-- Historical documentation: Manuel Bronstein, 26/4/2001,
-- extracted from UnivariateFreeAlgebra.
+++: Linear combinations over $R$ with respect to a linearly independent generating set.
+++: Elements need not have finite support, so a module structure over $R$ is not
+++: asserted even when $R$ is a ring.

define FreeLinearCombinationType(R:Join(ArithmeticType, ExpressionType)):
	Category == Join(ExpressionType, LinearCombinationType R) with {
	map: (R -> R) -> % -> %;
	++: Lifts a coefficient map $f$ to the mapping
	++: $$
	++: m \mapsto \sum_i f(r_i) e_i, \qquad m = \sum_i r_i e_i.
	++: $$
	++: Here the $e_i$ belong to the generating set.
	++: See \aldor{map! @ ((R -> R) -> % -> %)} for modification in place.
	map!: (R -> R) -> % -> %;
	++: Lifts the coefficient map as \aldor{map @ ((R -> R) -> % -> %)},
	++: modifying the argument in place without making a copy.
	default {
		map!(f:R -> R)(p:%):% == map(f) p;

		if R has Ring then {
			(n:Integer) * (p:%):% == { import from R; n::R * p; }
		}
	}
}
