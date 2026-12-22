----------------------------- alg_frering.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2004
-- Copyright (c) Marc Moreno Maza 2004
-- Copyright (c) INRIA 2004
-- Copyright (c) LIFL 2004
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FreeRRing: Manuel Bronstein/Marc Moreno Maza; 17/11/2004;
-- formerly called FreeAlgebra.
+++: FreeRRing R is a category for free R-rings over an arbitrary arithmetic system R and
+++: with respect to an arbitrary basis. Its elements are assumed to have finite support.
+++:
+++: $R$ denotes the coefficient domain.
define FreeRRing(R:Join(ArithmeticType, ExpressionType)):
	Category == Join(FreeModule R, FreeLinearArithmeticType R) with {
	if R has Ring then RRing(R pretend Ring);
	if R has CharacteristicZero then CharacteristicZero;
	if R has FiniteCharacteristic then FiniteCharacteristic;
	if R has RittRing then RittRing;
	+++: Returns true if $m = r \cdot 1$ for $r ∈ R$, false otherwise.
	+++:
	+++: $m$ denotes an element of the module.
	ground?: % -> Boolean;
	default {
		ground?(x:%):Boolean == leadingCoefficient(x)::% = x;
		if R has RittRing then
			inv(n:Integer):% == { import from R; inv(n)$R :: % };
	}
}

