----------------------------- sit_idxflar.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IndexedFreeLinearArithmeticType: Manuel Bronstein; 26/4/2001;
-- extracted from UnivariateFreeAlgebra.
+++: IndexedFreeLinearArithmeticType R is the category of arithmetic types containing
+++: linear combinations of their elements with coefficients in R with respect to a
+++: linearly independent generating set. Its elements are not assumed to have finite
+++: support, so this type cannot be asserted to be a Algebra R even when R is a Ring.
+++:
+++: $R$ denotes the coefficient domain. $E$ denotes the index domain.
define IndexedFreeLinearArithmeticType(R:Join(ArithmeticType, ExpressionType),
	E: ExpressionType): Category ==
		Join(IndexedFreeLinearCombinationType(R, E),
					FreeLinearArithmeticType R) with {
		+++: Returns $p+ceq$. The input may be destroyed or reused. It must be locally
		+++: allocated and must not share storage with other elements; operations can create
		+++: aliases. Use the returned value after the call.
		+++:
		+++: $e$ denotes the degree of the term to add.
		add!: (%, R, E, %) -> %;
}

