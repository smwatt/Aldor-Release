----------------------------- sit_freealg.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) Marc Moreno Maza 2001
-- Copyright (c) INRIA 2001
-- Copyright (c) LIFL 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FreeAlgebra: Manuel Bronstein/Marc Moreno Maza; 26/4/2001;
-- merged from UnivariateFreeFiniteAlgebra (Sumit), and DirectProductAsModule and
-- DirectSumAsModule (BasicMath).
+++: FreeAlgebra R is a category for free algebras over an arbitrary arithmetic system R
+++: and with respect to an arbitrary basis. Its elements are assumed to have finite
+++: support.
+++:
+++: $R$ denotes the coefficient domain.
define FreeAlgebra(R:Join(ArithmeticType, ExpressionType)):
	Category == FreeRRing R with {
	if R has Ring then Algebra(R pretend Ring);
}

