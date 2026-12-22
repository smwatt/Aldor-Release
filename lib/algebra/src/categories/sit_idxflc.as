----------------------------- sit_idxflc.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IndexedFreeLinearCombinationType: Manuel Bronstein; 26/4/2001;
-- extracted from UnivariateFreeAlgebra.
+++: IndexedFreeLinearCombinationType(R, E) is the category of types containing linear
+++: combinations of their elements with coefficients in R with respect to a linearly
+++: independent generating set. Its elements are not assumed to have finite support, so
+++: this type cannot be asserted to be a Module R even when R is a Ring.
+++:
+++: $R$ denotes the coefficient domain. $E$ denotes the index domain.
define IndexedFreeLinearCombinationType(R:Join(ArithmeticType, ExpressionType),
	E: ExpressionType): Category == FreeLinearCombinationType R with {
		+++: Returns $p+ce$. The input may be destroyed or reused. It must be locally
		+++: allocated and must not share storage with other elements. Some functions, like
		+++: reductum from FreeModule are not necessarily copying their arguments and can thus
		+++: create memory aliases. Use the returned value after the call.
		+++:
		+++: $e$ denotes the degree of the term to add.
		add!: (%, R, E) -> %;
		+++: Returns the coefficient of exponent $e$ in $p$.
		coefficient: (%, E) -> R;
		setCoefficient!: (%, E, R) -> %;
		+++: Returns the monomial with exponent $e$ and coefficient one.
		monomial: E -> %;
		+++: Returns the term $r e$ for scalar $r$ and exponent $e$.
		term: (R, E) -> %;
		default {
			add!(p:%, c:R, v:E):%	== add!(p, term(c, v));
			monomial(e:E):%		== term(1$R, e);
		}
}

