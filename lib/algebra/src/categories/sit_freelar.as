----------------------------- sit_freelar.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FreeLinearArithmeticType: Manuel Bronstein; 26/4/2001;
-- extracted from UnivariateFreeAlgebra.
+++: FreeLinearArithmeticType R is the category of arithmetic types containing linear
+++: combinations of their elements with coefficients in R with respect to a linearly
+++: independent generating set. Its elements are not assumed to have finite support, so
+++: this type cannot be asserted to be a Algebra R even when R is a Ring.
+++:
+++: $R$ denotes the coefficient domain.
define FreeLinearArithmeticType(R:Join(ArithmeticType, ExpressionType)):
	Category == Join(FreeLinearCombinationType R, LinearArithmeticType R);

