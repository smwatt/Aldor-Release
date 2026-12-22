----------------------------- sit_idxfalg.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) Marc Moreno Maza 2001
-- Copyright (c) INRIA 2001
-- Copyright (c) LIFL 2001
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IndexedFreeAlgebra: Manuel Bronstein/Marc Moreno Maza;
-- 26/4/2001; merged from UnivariateFreeFiniteAlgebra (Sumit), and DirectProductAsModule
-- and DirectSumAsModule (BasicMath).
+++: IndexedFreeAlgebra(R, E) is a category for free algebras over an arbitrary
+++: arithmetic system R, with respect to a linearly independent generating set E. Its
+++: elements are assumed to have finite support.
+++:
+++: $R$ denotes the coefficient domain. $E$ denotes the index domain.
define IndexedFreeAlgebra(R:Join(ArithmeticType, ExpressionType),
			E:Join(TotallyOrderedType, ExpressionType)):
	Category == IndexedFreeRRing(R, E) with {};

