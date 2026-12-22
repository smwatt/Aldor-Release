-------------------------- sal_lincomb.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1997
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

-- Historical documentation: Manuel Bronstein, 17/2/97, created.
+++: Additive types admitting linear combinations with coefficients in $R$.

define LinearCombinationType(R:AdditiveType): Category == AdditiveType with {
	*: (R, %) -> %;
	++: Scalar multiplication. See \aldor{times! @ ((R, %) -> %)} for storage reuse.
	add!: (%, R, %) -> %;
	++: Returns $p + r q$ for the three arguments $p,r,q$.
	++: The first argument may be destroyed or reused. It must be locally allocated
	++: and must not share storage with other elements; operations may create aliases.
	++: See \aldor{times! @ ((R, %) -> %)}.
	times!: (R, %) -> %;
	++: Scalar multiplication, allowing the second argument to be destroyed or reused.
	++: That argument must be locally allocated and must not share storage with
	++: other elements; operations may create aliases.
	default {
		add!(p:%, c:R, q:%):%	== add!(p, c * q);
		times!(c:R, p:%):%	== c * p;
	}
}
