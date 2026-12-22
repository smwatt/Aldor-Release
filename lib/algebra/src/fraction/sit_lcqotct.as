------------------------ sit_lcqotct.as ---------------------------
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

macro {
	I == MachineInteger;
	V == Vector;
}


-- Historical documentation: LinearCombinationFraction: Manuel Bronstein; 15/2/2000;
-- created.
+++: LinearCombinationFraction(R, LR, Q, LQ) is a category for domains providing
+++: conversions between types integral and rational coefficients.
+++:
+++: $R$ denotes an integral domain. ${LR}$ denotes a type over R. $Q$ denotes a
+++: fraction domain of R. ${LQ}$ denotes a type over Q.
define LinearCombinationFraction(R:IntegralDomain, LR:LinearCombinationType R,
	Q:FractionCategory R, LQ:LinearCombinationType Q): Category == with {
	+++: Returns $c A$ as a rational element.
	+++:
	+++: $c$ denotes a fraction. $A$ denotes an integral element.
	*: (Q, LR) -> LQ;
	+++: Returns $(a, A)$ such that $A = a B$ is integral. If R is a GcdDomain, then
	+++: $A$ is primitive.
	+++:
	+++: $B$ denotes a rational element.
	makeIntegral: LQ -> (R, LR);
	if Q has FractionByCategory0 R then {
		+++: Returns $(μ, A)$ such that $A = \mbox{shift}(B, μ)$ is integral.
		+++:
		+++: $B$ denotes a rational element.
		makeIntegralBy: LQ -> (Integer, LR);
	}
	+++: Returns $A$ as a rational element.
	+++:
	+++: $A$ denotes an integral element.
	makeRational: LR -> LQ;
	if Q has FractionFieldCategory0 R then {
		+++: Returns $(a, B)$ such that $A = a B$, and $B$ is a normalized rational
		+++: element.
		+++:
		+++: The normalization depends on the actual type LQ. For polynomials, it means that
		+++: the leading coefficient is $1$, for vectors that the first coordinate is
		+++: $1$, etc.
		+++:
		+++: Arguments: $A$: an integral element.
		normalize: LR -> (R, LQ);
	}
}
