----------------------------- sit_ugring.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: UnivariateGcdRing: Manuel Bronstein; 20/9/95; created.
+++: Rings which export a gcd algorithm for univariate polynomials over themselves.
define UnivariateGcdRing: Category == GcdDomain with {
	+++: Returns a polynomial gcd procedure computing $\gcd(p,q)$.
	gcdUP: (P: UnivariatePolynomialAlgebra0 %) -> (P, P) -> P;
	+++: Returns a polynomial gcd procedure computing $\gcd(p,q)$, allowing the storage
	+++: of $p$ and $q$ to be destroyed or reused.
	gcdUP!: (P: UnivariatePolynomialAlgebra0 %) -> (P, P) -> P;
	+++: Returns $(g, y, z)$ such that $g = \gcd(p, q)$, $p = g y$ and
	+++: $q = g z$.
	+++:
	+++: $P$ denotes a polynomial type.
	gcdquoUP: (P: UnivariatePolynomialAlgebra0 %) -> (P, P) -> (P, P, P);
	default {
		gcdUP!(P: UnivariatePolynomialAlgebra0 %):(P,P) -> P == {
			(p:P, q:P):P +-> gcdUP(P)(p, q);
		}

		gcdquoUP(P: UnivariatePolynomialAlgebra0 %):(P,P)->(P,P,P) == {
			gcdP := gcdUP P;
			(p:P, q:P):(P, P, P) +-> {
				g := gcdP(p, q);
				(g, quotient(p, g), quotient(q, g));
			}
		}
	}
}

