------------------------------ sit_ncid.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: NonCommutativeIntegralDomain: Manuel Bronstein; 22/11/94;
-- created.
+++: Non-commutative integral domains.
define NonCommutativeIntegralDomain: Category == Ring with {
	+++: Returns either $q$ such that $x = y\, q$ if such a $q$ exists, failed
	+++: otherwise.
	+++:
	+++: See rightExactQuotient(NonCommutativeIntegralDomain).
	+++:
	+++: $x$ denotes the numerator. $y$ denotes the denominator.
	leftExactQuotient: (%, %) -> Partial %;
	+++: Returns either $q$ such that $x = q\, y$ if such a $q$ exists, failed
	+++: otherwise.
	+++:
	+++: See leftExactQuotient(NonCommutativeIntegralDomain).
	+++:
	+++: $x$ denotes the numerator. $y$ denotes the denominator.
	rightExactQuotient: (%, %) -> Partial %;
	default { commutative?:Boolean == false }
}
