------------------------------- sit_monoid.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: Monoid: Manuel Bronstein; 24/3/99; created.
+++: Monoids, not necessarily commutative.
define Monoid: Category == ExpressionType with {
        +++: Returns the constant $1$.
        1: %;
	+++: Returns the product $x y$.
	+++:
	+++: $x,y$ denote elements of the monoid.
	*: (%, %) -> %;
	+++: Returns $x^n$ for the element $x$ and nonnegative exponent $n$.
	^: (%, Integer) -> %;
	+++: Returns true if $x = 1$, false otherwise.
	+++:
	+++: $x$ denotes an element of the monoid.
	one?: % -> Boolean;
        +++: Returns $xy$. The input may be destroyed or reused. It must be locally
        +++: allocated and must not share storage with other elements; operations can
        +++: create aliases. Use the returned value after the call.
        times!: (%, %) -> %;
	default {
		local copy?:Boolean	== % has CopyableType;
		one?(a:%):Boolean	== a = 1;

		times!(a:%, b:%):% == {
			one? a => { copy?=>copy(b)$(% pretend CopyableType); b }
			a * b;
		}
	}
}
