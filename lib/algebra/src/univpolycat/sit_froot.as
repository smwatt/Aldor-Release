----------------------------- sit_froot.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1996
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1996-97
-----------------------------------------------------------------------------

#include "algebra"

macro {
	Z  == Integer;
	RR == FractionalRoot Z;
	GEN== Generator;
}


-- Historical documentation: FractionalRoot: Manuel Bronstein; 11/12/96; created
-- RationalRoot.
-- Historical documentation: FractionalRoot: Manuel Bronstein; 17/8/2000; added the
-- parameter R, changed type name.
+++: FractionalRoot(R) provides fractions of R with multiplicities.
FractionalRoot(R:CommutativeRing): ExpressionType with {
	+++: Return true if r is in R, false otherwise.
	+++:
	+++: $r$ denotes a root.
	integral?: % -> Boolean;
	+++: Creates the root $a$ with multiplicity $n$.
	integralRoot: (R, Z) -> %;
	+++: Creates the root $a/b$ with multiplicity $n$.
	fractionalRoot: (R, R, Z) -> %;
	+++: Returns the value of the integral root $r$, ignoring its multiplicity.
	+++:
	+++: See value.
	+++:
	+++: $r$ denotes a root.
	integralValue: % -> R;
	+++: Return the multiplicity of $r$.
	+++:
	+++: $r$ denotes a root.
	multiplicity: % -> Z;
	+++: Sets the multiplicity of $r$ to $m$ and returns $r$.
	+++:
	+++: $r$ denotes a root. $m$ denotes its new multiplicity.
	setMultiplicity!: (%, Z) -> %;
	+++: Return $(n, d)$ such that the value of $r$ is $n/d$.
	+++:
	+++: See integralValue.
	+++:
	+++: $r$ denotes a root.
	value: % -> (R, R);
} == add {
	Rep == Record(num:R, den:R, mult:Z);

	import from Z, R, Rep;

	value(r:%):(R, R)		== (numerator r, denominator r);
	integralValue(r:%):R		== { assert(integral? r); numerator r }
	multiplicity(r:%):Z		== rep(r).mult;
	integralRoot(n:R, e:Z):%	== { assert(e > 0); per [n, 1, e] }
	integral?(r:%):Boolean		== one? denominator r;
	local numerator(r:%):R		== rep(r).num;
	local denominator(r:%):R	== rep(r).den;

	if R has Field then {
		fractionalRoot(n:R, d:R, e:Z):% == {
			import from Boolean;
			assert(~zero? d); assert(e > 0);
			per [n/d, 1, e];
		}
	}
	else if R has GcdDomain then {
		fractionalRoot(n:R, d:R, e:Z):% == {
			import from Boolean;
			assert(~zero? d); assert(e > 0);
			zero? n => per [0, 1, e];
			(g, nn, dd) := gcdquo(n, d);
			unit? dd => per [quotient(nn, dd), 1, e];
			per [nn, dd, e];
		}
	}
	else {
		fractionalRoot(n:R, d:R, e:Z):% == {
			import from Boolean, Partial R;
			assert(~zero? d); assert(e > 0);
			zero? n => per [0, 1, e];
			failed?(u := exactQuotient(n, d)) => per [n, d, e];
			per [retract u, 1, e];
		}
	}

	(a:%) = (b:%):Boolean ==
		numerator(a) = numerator(b) and
			denominator(a) = denominator(b) and
				multiplicity(a) = multiplicity(b);

	extree(r:%):ExpressionTree == {
		import from List ExpressionTree;
		ExpressionTreeList [extree value r, extree multiplicity r];
	}

	local extree(n:R, d:R):ExpressionTree == {
		import from List ExpressionTree;
		tnum := extree n;
		one? d => tnum;
		ExpressionTreeQuotient [tnum, extree d];
	}

	setMultiplicity!(r:%, e:Z):% == {
		assert(e > 0);
		rep(r).mult := e;
		r;
	}
}

