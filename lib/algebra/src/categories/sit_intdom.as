------------------------------- sit_intdom.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: IntegralDomain: Manuel Bronstein; 21/11/94; created.
-- Historical documentation: IntegralDomain: Manuel Bronstein; 24/09/96; added order.
-- Historical documentation: IntegralDomain: Manuel Bronstein; 06/06/2002; moved quotients
-- from ComRing to here.
+++: Commutative integral domains.
define IntegralDomain: Category == CommutativeRing with {
	+++: divDiffProd(a1, a2, b1, b2, q) returns $(a1\,a2 - b1\,b2)/q$.
	divDiffProd: (%,%,%,%,%) -> %;
	+++: divSumProd(a1, a2, b1, b2, c1, c2, q) returns $(a1\,a2 + b1\,b2 + c1\,c2)/q$.
	divSumProd: (%,%,%,%,%,%,%) -> %;
	+++: Returns the unique q such that $x = q\, y$ if such a q exists, failed otherwise.
	+++:
	+++: See quotient.
	+++:
	+++: $x$ denotes the numerator. $y$ denotes the denominator.
	exactQuotient: (%, %) -> Partial %;
	+++: order(a)(b) returns the unique nonnegative integer $n = \nu_a(b)$ such that
	+++: $a^n \mid b$ and $a^{n+1} \nodiv b$, while order(a) returns the map
	+++: $b \to \nu_a(b)$.
	+++:
	+++: order(a) makes some precalculations based on a, so if you need to use order(a)(b)
	+++: several times with the same a and different b's, it is more efficient to compute
	+++: order(a) once and assign it, as in the example below. In addition, if you need to
	+++: compute $b / a^{\nu_a(b)}$, then it is more efficient to use the orderquo
	+++: function.
	+++:
	+++: The following function computes the orders at $x^2 + 1$ of a list of polynomials
	+++: $l := [p_1,\dots,p_n]$:
	+++:
	+++: ~~~aldor
	+++: orders(l:List DenseUnivariatePolynomial Integer):List Integer == {
	+++:     import from DenseUnivariatePolynomial Integer;
	+++:     nu := order(monom * monom + 1);    -- order function at x^2 + 1
	+++:     [nu(p) for p in l];
	+++: }
	+++: ~~~
	+++:
	+++: See orderquo.
	+++:
	+++: $a$ denotes a nonunit element of the domain. $b$ denotes a nonzero element of
	+++: the domain.
	order: % -> % -> Integer;
	+++: orderquo(a)(b) returns $(n, c)$ such that $b = c a^n$ and $a \nodiv c$,
	+++: while orderquo(a) returns the map $b →$ orderquo(a)(b).
	+++:
	+++: orderquo(a) makes some precalculations based on a, so if you need to use
	+++: orderquo(a)(b) several times with the same a and different b's, it is more
	+++: efficient to compute orderquo(a) once and assign it.
	+++:
	+++: See order.
	+++:
	+++: $a$ denotes a nonunit element of the domain. $b$ denotes a nonzero element of
	+++: the domain.
	orderquo: % -> % -> (Integer, %);
	+++: Returns the unique $q$ with $x=q y$, assuming $y$ divides $x$ exactly.
	+++: A nonzero remainder may produce a wrong quotient instead of an error; use
	+++: exactQuotient if divisibility is uncertain. Known exact division can be more
	+++: efficient than other divisions.
	+++:
	+++: See exactQuotient.
	quotient: (%, %) -> %;
	+++: Exact quotient of $x$ by $y$, with the same exact-divisibility precondition
	+++: as quotient. A nonzero remainder may produce a wrong quotient instead of an error.
	+++: The storage of $x$ may be destroyed or reused.
	quotient!: (%, %) -> %;
	+++: Returns the map $x↦{quotient}(x,y)$. Use it only when $y$
	+++: divides $x$ exactly; otherwise it may return a wrong quotient rather than an
	+++: error.
	quotientBy: % -> (% -> %);
	+++: Returns the map $x↦{quotient!}(x,y)$, allowing the storage of
	+++: $x$ to be destroyed or reused. Use it only for exact divisibility; otherwise it
	+++: may return a wrong quotient rather than an error.
	quotientBy!: % -> (% -> %);
	default {
		reciprocal(x:%):Partial(%)	== exactQuotient(1, x);
		quotient!(x:%, y:%):%		== quotient(x, y);

		order(a:%)(b:%):Integer == {
			(n, c) := orderquo(a)(b);
			n;
		}

		orderquo(a:%)(b:%):(Integer, %) == {
			import from Boolean, Partial %;
			assert(~zero? a and ~zero? b and ~unit? a);
			n:Integer := 0;
			while ~failed?(u := exactQuotient(b, a)) repeat {
				n := next n; b := retract u;
			}
			(n, b);
		}

		quotientBy(l:%):(%->%) == {
			import from Partial %;
			one? l => (a:%):% +-> a;
			failed?(u := reciprocal l) => (a:%):% +-> quotient(a,l);
			retru := retract u;
			(a:%):% +-> retru * a;
		}

		quotientBy!(l:%):(%->%) == {
			import from Partial %;
			one? l => (a:%):% +-> a;
			failed?(u:= reciprocal l) => (a:%):% +-> quotient!(a,l);
			retru := retract u;
			(a:%):% +-> times!(a, retru);
		}

		quotient(x:%, y:%):% == {
			import from Partial %;
			retract exactQuotient(x, y);
		}

		divDiffProd(a1:%, a2:%, b1:%, b2:%, q:%):% ==
			quotient(a1 * a2 - b1 * b2, q);

		divSumProd(a1:%, a2:%, b1:%, b2:%, c1:%, c2:%, q:%):% ==
			quotient(a1 * a2 + b1 * b2 + c1 * c2, q);
	}
}
