----------------------------- alg_idxfrng.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2004
-- Copyright (c) Marc Moreno Maza 2004
-- Copyright (c) INRIA 2004
-- Copyright (c) LIFL 2004
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IndexedFreeRRing: Manuel Bronstein/Marc Moreno Maza;
-- 17/11/2004; formerly called IndexedFreeAlgebra.
+++: IndexedFreeRRing(R, E) is a category for free R-rings over an arbitrary arithmetic
+++: system R, with respect to a linearly independent generating set E. Its elements are
+++: assumed to have finite support.
+++:
+++: $R$ denotes the coefficient domain. $E$ denotes the index domain.
define IndexedFreeRRing(R:Join(ArithmeticType, ExpressionType),
			E:Join(TotallyOrderedType, ExpressionType)):
	Category == Join(FreeRRing R, IndexedFreeModule(R, E),
			IndexedFreeLinearArithmeticType(R, E));

