------------------------------- sit_abmon.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: AbelianMonoid: Manuel Bronstein; 24/3/99; created.
+++: Commutative monoids.
define AbelianMonoid: Category == ExpressionType with {
	+++: Returns the constant $0$.
	0: %;
        +++: Returns the sum $x+y$.
        +++:
        +++: $x,y$ denote elements of the monoid.
        +: (%, %) -> %;
	+++: Returns the product $n x$.
	+++:
	+++: $x$ denotes an element of the monoid to be multiplied by n.
	*: (Integer, %) -> %;
	+++: Returns $x+y$. The input may be destroyed or reused. It must be locally
	+++: allocated and must not share storage with other elements; operations can create
	+++: aliases. Use the returned value after the call.
	add!: (%, %) -> %;
	+++: Returns the result of $x = 0$ using the semantics of $=$ of the monoid.
	+++:
	+++: $x$ denotes an element of the monoid.
	zero?: % -> Boolean;
	default {
		local copy?:Boolean	== % has CopyableType;
		zero?(x:%):Boolean	== x = 0;

		add!(a:%, b:%):% == {
			zero? a => { copy?=>copy(b)$(% pretend CopyableType);b }
			a + b;
		}
	}
}
