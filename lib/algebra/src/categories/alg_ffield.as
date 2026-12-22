------------------------------- alg_ffield.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FiniteField: Manuel Bronstein; 17/11/99; created.
+++: Finite fields.
define FiniteField:Category == Join(Field,FiniteCharacteristic,FiniteSet) with {
	+++: Returns the extension degree of the field, i.e. its dimension as a vector space
	+++: over its prime fields. In other words, the size of the field is $p^{degree}$
	+++: where p is the characteristic.
	degree: Integer;
	+++: Returns $y$ such that $y^p=x$, where $p$ is the characteristic of the
	+++: field.
	pthRoot: % -> %;
	+++: Returns $y$ such that $y^p=x$, where $p$ is the characteristic, without
	+++: copying $x$. Use the returned value after the call, as in the following example.
	+++:
	+++: ~~~aldor
	+++: x := pthRoot! x;
	+++: ~~~
	pthRoot!: % -> %;
	default {
		local copy?:Boolean == % has CopyableType;

		(a:%)^(n:Integer):% == {
			import from PthPowering %;
			n > 0 => pExponentiation(a, n);
			inv pExponentiation(a, -n);
		}

		-- if size is p^d, then (x^(p^(d-1)))^p = x
		pthRoot(x:%):% == {
			import from Integer;
			copy? => {
				one? degree => x;
				pthRoot!(copy(x)$(% pretend CopyableType));
			}
			for i in 1..prev(degree) repeat x := pthPower! x;
			x;
		}

		-- if size is p^d, then (x^(p^(d-1)))^p = x
		pthRoot!(x:%):% == {
			import from Integer;
			for i in 1..prev(degree) repeat x := pthPower! x;
			x;
		}
	}
}

