------------------------ sit_qotbyc0.as ---------------------------
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it ©INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

macro Z == Integer;


-- Historical documentation: FractionByCategory0: Manuel Bronstein; 9/6/98; created.
+++: FractionByCategory0(R) is the category of fractions of the integral domain R by some
+++: nonzero nonunit $p ∈ R$, i.e. the set of all fractions whose denominator is a
+++: power of p.
define FractionByCategory0(R:IntegralDomain):Category==FractionCategory R with {
	+++: Returns $n$ such that $x = a p^n$ and $a ∈ R$, $p \nodiv a$.
	+++:
	+++: $x$ denotes a fraction whose denominator is a power of p.
	order: % -> Z;
	+++: Returns $x p^n$.
	+++:
	+++: $x$ denotes a fraction whose denominator is a power of p. $n$ denotes an
	+++: exponent.
	shift: (%, Z) -> %;
}
