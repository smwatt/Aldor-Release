----------------------------- sit_fring.as --------------------------------
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"

macro {
	Z == Integer;
	FR == FractionalRoot;
	POL == UnivariatePolynomialAlgebra0;
}


-- Historical documentation: FactorizationRing: Manuel Bronstein; 27/4/98; created.
+++: Rings that export an algorithm for factoring univariate polynomials over themselves
+++: into irreducibles.
define FactorizationRing:Category== Join(GcdDomain, RationalRootRing) with {
	+++: Returns $(c, p_1^{e_1} \cdots p_n^{e_n})$ such that each $p_i$ is
	+++: irreducible, the $p_i$'s have no common factors, and
	+++:
	+++: $$
	+++: p = c\;\prod_{i=1}^n p_i^{e_i}\,.
	+++: $$
	+++:
	+++: $P$ denotes a polynomial type.
	factor: (P:POL %) -> P -> (%, Product P);
	+++: Generates all roots of $p$ in the fraction field of the coefficient ring.
	fractionalRoots: (P:POL %) -> P -> Generator FR %;
	+++: Generates all roots of $p$ in the coefficient ring.
	roots: (P:POL %) -> P -> Generator FR %;
	default {
		roots(P:POL %):P -> Generator FR % == {
			froots := fractionalRoots P;
			(p:P):Generator FR % +-> generate {
				import from FR %;
				for z in froots p | integral? z repeat yield z;
			}
		}

		fractionalRoots(P:POL %):P -> Generator FR % == {
			fact := factor P;
			(p:P):Generator FR % +-> generate {
				import from Z, FR %, Product P;
				(c, fp) := fact p;
				for term in fp repeat {
					(q, n) := term;
					if one? degree q then {
						num := - coefficient(q, 0);
						den := leadingCoefficient q;
						yield fractionalRoot(num,den,n);
					}
				}
			}
		}
	}
}

