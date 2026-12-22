----------------------------- sit_ufalg.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "algebra"

macro Z == Integer;


-- Historical documentation: UnivariateFreeLinearArithmeticType: Manuel Bronstein; 22/5/95;
-- created.
-- Historical documentation: UnivariateFreeLinearArithmeticType: Thom Mulders; 27/5/97;
-- added partial add!.
-- Historical documentation: UnivariateFreeLinearArithmeticType: Manuel Bronstein;
-- 14/4/2000; allowed infinite dimensional algebras.
-- Historical documentation: UnivariateFreeLinearArithmeticType: Manuel Bronstein;
-- 26/4/2001; extracted FreeLinearCombinationType and FreeLinearArithmeticType, changed
-- name from UnivariateFreeAlgebra to UnivariateFreeLinearArithmeticType.
+++: UnivariateFreeLinearArithmeticType is a common category for commutative and
+++: noncommutative univariate polynomials and power series with coefficients in an
+++: arbitrary arithmetic system R and with respect to an arbitrary basis
+++: $(P_n)_{n ≥ 0}$. Its elements are not assumed to have finite support, so this
+++: type cannot be asserted to be an RRing R even when R is a Ring.
+++:
+++: $R$ denotes the coefficient domain.
define UnivariateFreeLinearArithmeticType(R:Join(ArithmeticType, ExpressionType)):
	Category == IndexedFreeLinearArithmeticType(R, Z) with {
	+++: Returns the polynomial or series as an expression tree using the supplied tree as
	+++: root variable.
	apply: (%, ExpressionTree) -> ExpressionTree;
	+++: Writes the polynomial or series to the output port using the supplied symbol as
	+++: root variable, and returns the port. For example:
	+++:
	+++: ~~~aldor
	+++: import from Integer, DenseUnivariatePolynomial Integer;
	+++:
	+++: p := term(1, 3) + term(2, 1) - term(1, 0);  -- p = x^3 + 2 x - 1
	+++: stdout(map((n:Integer):Integer +-> n + n)(p), -"x");
	+++: ~~~
	+++:
	+++: writes to standard output:
	+++:
	+++: ~~~text
	+++:        2*x^3+4*x-2
	+++: ~~~
	apply: (TextWriter, %, Symbol) -> TextWriter;
	+++: Returns a generator that produces all the coefficients of $m$, including the
	+++: ones which are 0.
	+++:
	+++: See generator from UnivariateFreeRing, terms from UnivariateFreeRing.
	+++:
	+++: $m$ denotes an element of the module.
	coefficients: % -> Generator R;
	+++: Returns $P_1$, i.e. the term with degree 1 and coefficient 1.
	+++:
	+++: See monomial from IndexedFreeLinearCombinationType.
	monom: %;
	+++: Returns $\sum_{i≥\max(0,-m)}a_i P_{i+m}$, where $p=\sum_{i≥0}a_iP_i$.
	shift: (%, Z) -> %;
	+++: Returns $\sum_{i≥\max(0,-m)}a_i P_{i+m}$, where $p=\sum_{i≥0}a_iP_i$. The
	+++: input may be destroyed or reused. It must be locally allocated and must not share
	+++: storage with other elements; operations can create aliases. Use the returned value
	+++: after the call.
	shift!: (%, Z) -> %;
	+++: Returns the truncation $\sum_{i=0}^{m-1}a_iP_i$ at order $m$, where
	+++: $p=\sum_{i≥0}a_iP_i$.
	truncate: (%, Z) -> %;
	+++: Returns the truncation $\sum_{i=0}^{m-1}a_iP_i$ at order $m$, where
	+++: $p=\sum_{i≥0}a_iP_i$. The input may be destroyed or reused. It must be locally
	+++: allocated and must not share storage with other elements; operations can create
	+++: aliases. Use the returned value after the call.
	truncate!: (%, Z) -> %;
	default {
		coerce(c:R):%		== { import from Z; term(c, 0); }
		monom:%			== { import from Z; monomial 1; }
		shift!(p:%, n:Z):%	== shift(p, n);
		truncate!(p:%, n:Z):%	== truncate(p, n);

		truncate(p:%, n:Z):% == {
			assert(n >= 0);
			q:% := 0;
			for i in prev(n)..0 by -1 repeat
				q := add!(q, coefficient(p, i), i);
			q;
		}

		apply(port:TextWriter, p:%, v:Symbol):TextWriter == {
			import from ExpressionTree;
			-- tex(port, p extree v);
			infix(port, p extree v);
		}
	}
}
