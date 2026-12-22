----------------------------- sit_idxfmod.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) Marc Moreno Maza 2001
-- Copyright (c) INRIA 2001
-- Copyright (c) LIFL 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IndexedFreeModule: Manuel Bronstein/Marc Moreno Maza;
-- 26/4/2001; merged from UnivariateFreeFiniteAlgebra (Sumit) and MonoidRing (BasicMath).
+++: IndexedFreeModule(R, E) is a category for free modules over an arbitrary arithmetic
+++: system R, with respect to a linearly independent generating set E. Its elements are
+++: assumed to have finite support.
+++:
+++: $R$ denotes the coefficient domain. $E$ denotes the index domain.
define IndexedFreeModule(R:Join(ArithmeticType, ExpressionType),
			E:Join(TotallyOrderedType, ExpressionType)): Category ==
	Join(FreeModule R, IndexedFreeLinearCombinationType(R, E)) with {
		if R has HashType and E has HashType then HashType;
		if R has SerializableType and E has SerializableType then _
			SerializableType;
		+++: Returns the largest exponent with nonzero coefficient in $p$, or an arbitrary
		+++: value in $E$ when $p=0$.
		+++:
		+++: See leadingCoefficient from FreeModule, leadingMonomial, trailingCoefficient from FreeModule, trailingMonomial.
		degree: % -> E;
		+++: Returns the smallest exponent with nonzero coefficient in $p$, or an arbitrary
		+++: value in $E$ when $p=0$.
		trailingDegree: % -> E;
		+++: Generates pairs $(a,e)$ with $a\ne0$ in decreasing exponent order,
		+++: independently of the representation.
		+++:
		+++: For example:
		+++:
		+++: ~~~aldor
		+++: import from Integer, DenseUnivariatePolynomial Integer;
		+++:
		+++: x := monom;
		+++: p := x^3 + 2*x - 1;
		+++: for term in p repeat { (c, n) := term; print << c << "," << n << newline }
		+++: ~~~
		+++:
		+++: writes to the standard stream print:
		+++:
		+++: ~~~text
		+++: 1,3
		+++: 2,1
		+++: -1,0
		+++: ~~~
		+++:
		+++: See coefficients from FreeLinearCombinationType, revert.
		generator: % -> Generator Cross(R, E);	-- decreasing
		+++: Generates pairs $(a,e)$ with $a≠0$ in increasing exponent order,
		+++: independently of the representation.
		terms: % -> Generator Cross(R, E);	-- increasing
		+++: Returns $(a_n,e_n)$ when $p=\sum_{i=m}^n a_i e_i$ with $a_n≠0≠ a_m$.
		+++: Undefined when $p=0$.
		+++:
		+++: See degree, leadingCoefficient from FreeModule, trailingCoefficient from FreeModule, trailingDegree.
		leadingTerm: % -> (R, E);
		+++: Returns $(a_m,e_m)$ when $p=\sum_{i=m}^n a_i e_i$ with $a_n≠0≠ a_m$.
		+++: Undefined when $p=0$.
		trailingTerm: % -> (R, E);
		+++: Returns $e_n$ when $p=\sum_{i=m}^n a_i e_i$ with $a_n≠0≠ a_m$, or
		+++: zero when $p=0$.
		leadingMonomial: % -> %;
		+++: Returns $e_m$ when $p=\sum_{i=m}^n a_i e_i$ with $a_n≠0≠ a_m$, or
		+++: zero when $p=0$.
		trailingMonomial: % -> %;
		default {
			leadingMonomial(p:%):% == {
				zero? p => 0;
				monomial degree p;
			}

			trailingMonomial(p:%):% == {
				zero? p => 0;
				monomial trailingDegree p;
			}
		}
}
