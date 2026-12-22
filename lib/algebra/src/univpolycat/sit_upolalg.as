----------------------------- sit_upolalg.as ----------------------------------
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

macro {
	I	== MachineInteger;
	Z	== Integer;
}


-- Historical documentation: UnivariatePolynomialRing: Manuel Bronstein; 16/6/2000;
-- separated from sit_uffalg.as.
+++: UnivariatePolynomialRing is a common category for commutative and noncommutative
+++: univariate polynomials with coefficients in an arbitrary arithmetic system R and
+++: with respect to the power basis $(x^n)_{n ≥ 0}$.
+++:
+++: $R$ denotes the coefficient domain.
define UnivariatePolynomialRing(R:Join(ArithmeticType, ExpressionType)):
	Category == UnivariateFreeRing R with {
	if R has Parsable then Parsable;
	+++: add!(p, c, m, q, n, N) computes all the terms of degree at least $n$ and at most
	+++: $N$ of
	+++:
	+++: $$
	+++: p + c x^m q = \sum_{i=0}^{d+m} (a_i + c b_{i-m}) x^i\,,
	+++: $$
	+++:
	+++: where $p = \sum_{i=0}^d a_i x^i$ and $q = \sum_{i=0}^d b_i x^i$. Note that
	+++: $m$ is allowed to be negative. For efficiency reasons it is sometimes sufficient
	+++: to compute some terms of that sum only. All other coefficients of $p$ are not
	+++: changed.
	+++:
	+++: The storage used by p is allowed to be destroyed or reused, so p is lost after this
	+++: call. This may cause p to be destroyed, so do not use this unless p has been
	+++: locally allocated, and is thus guaranteed not to share space with other
	+++: polynomials. Some functions, like reductum are not necessarily copying their
	+++: arguments and can thus create memory aliases.
	+++:
	+++: $p$ denotes a polynomial (to be destroyed). $m$ denotes the degree of the
	+++: monomial to add. $q$ denotes a polynomial to be multiplied by $c x^m$ and
	+++: added to p. $n$ denotes a lower threshold. $N$ denotes an upper treshold.
	add!: (%, R, Z, %, Z, Z) -> %;
	+++: Returns $p(q)=\sum_{i=0}^na_iq^i$, where $p=\sum_{i=0}^na_ix^i$.
	compose: (%, %) -> %;
	+++: Returns $p(x-r)$.
	translate: (%, R) -> %;
	default {
		local dummy:Symbol == { import from String; -"dummy"; }

		translate(p:%, r:R):% == {
			zero? r => p;
			compose(p, monom - r::%);
		}

		add!(p:%, c:R, n:Z, q:%):% ==
			add!(p, c, n, q, 0, max(degree p, degree q + n));

		apply(p:%, x:ExpressionTree):ExpressionTree == {
			import from Boolean, R, List ExpressionTree;
			import from UnivariateMonomial(R, dummy);
			zero? p => extree(0@R);
			l:List(ExpressionTree) := empty;
			for term in p repeat {
				m := monomial(term)@UnivariateMonomial(R,dummy);
				l := cons(m x, l);
			}
			assert(~empty? l);
			empty? rest l => first l;
			ExpressionTreePlus reverse! l;
		}

		compose(p:%, q:%):% == {
			import from Z;
			q = monom => p;
			pq:% := 0;
			zero? q => pq;
			qn:% := 1;
			d:Z := 0;
			for term in terms p repeat {	-- low to high
				(c, n) := term;
				for i in 1..n - d repeat
					zero?(qn := q * qn) => return pq;
				pq := add!(pq, c * qn);
				d := n;
			}
			pq;
		}

		if R has Parsable then {
			import from ExpressionTree;
			-- TEMPORARY: CONSTANT CAUSE RUNTIME BOMB (1173)
			-- local xtree:ExpressionTree	== extree monom;
			-- local xtree?:Boolean		== leaf? xtree;
			local xtree():ExpressionTree	== extree monom;
			local xtree?():Boolean		== leaf? xtree();

			eval(l:ExpressionTreeLeaf):Partial % == {
				import from R, Partial R;
				-- xtree? and l = leaf xtree => [monom];
				xtree?() and l = leaf xtree() => [monom];
				failed?(u := eval(l)$R) => failed;
				[retract(u)::%];
			}

			eval(p:MachineInteger,l:List ExpressionTree):Partial %==
			{
				import from R, Partial R, ParsingTools %;
				failed?(u := evalArith(p, l)) => {
					failed?(v := eval(p, l)$R) => failed;
					[retract(v)::%];
				}
				u;
			}
		}
	}
}
