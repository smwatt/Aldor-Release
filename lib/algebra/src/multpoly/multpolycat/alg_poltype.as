--------------------------- alg_poltype.as ------------------------------------
--
-- Copyright (c) Manuel Bronstein 2004
-- Copyright (c) Marc Moreno Maza 2004
-- Copyright (c) INRIA, LIFL, UWO 2004
--
-----------------------------------------------------------------------------


#include "algebra"

macro {
	Z   == Integer;
	UPR == IndexedFreeRRing(R, Z);
	UPP == IndexedFreeRRing(%, Z);
	SUP == SparseUnivariatePolynomial;
}

-- Historical documentation: PolynomialTypeRing: Marc Moreno Maza; 08/07/2001; created as
-- part of PolynomialRing0.
-- Historical documentation: PolynomialTypeRing: Manuel Bronstein; 18/11/2004; extracted
-- from PolynomialRing0.
+++: Standard filtered rings generated over $R$ by power products
+++: $v_1^{e_1}\cdots v_n^{e_n}$ with $v_i∈ V$ and $e_i∈ℕ$. No
+++: commutativity is assumed between variables or between $R$ and $V$.
define PolynomialTypeRing(R:Join(ArithmeticType, ExpressionType),
		V:ExpressionType):Category == StandardFilteredRing(R, V) with {
	coefficient: (%, V, Z) -> %;
		++ coefficient(p,v,n) returns q s.t. p = q v^n.
	coefficient: (%, List V, List Z) -> %;
		++ coefficient(p,[v1,...,vk],[n1,...,nk] returns q s.t.
		++ p = q v1^n1 ... vk^nk.
	degree: (%, V) -> Z;
		++ `degree(p,v)' returns the degree of `p' w.r.t. `v'.
	degrees: % -> Generator(Cross(V, Z));
		++ `degree(p)' traverses the elements of the list
		++ `[(v,degree(p,v)) for v in variables(v)]'. 
	if V has TotallyOrderedType then {
		initial: % -> %;
			++ returns the leading coeff w.r.t. the main variable
	}
	leadingCoefficient: (%, V) -> %;
		++ `leadingCoefficient(p,v)' returns the leading coefficient
		++ of `p' regarded as univariate polynomial in `v'.
	multivariate: (P: UPR) -> ((up: P, v: V) -> %);
		++: Converts an anonymous univariate
		++: polynomial to a polynomial in the variable $v$.
	multivariate: (P: UPP) -> ((up: P, v: V) -> %);
		++: Converts an anonymous univariate
		++: polynomial to a polynomial in the variable $v$.
	reductum: (%, V) -> %;
		++ `reductum(p,v)' returns the reductum
		++ of `p' regarded as univariate polynomial in `v'.
	univariate: (P: UPP) -> ((p: %, v: V) -> P);
		++: Converts the multivariate polynomial
		++: $p$ into a univariate polynomial in $v$, whose coefficients
		++: are still multivariate polys (in all the other variables).
	if V has TotallyOrderedType then {
		univariate: (P: UPP) -> ((p: %) -> P);
			++: Converts the multivariate poly
			++: $p$ into a univariate poly in its main variable, whose
			++: coefficients are still multivariate polynomials (in
			++: all the other variables).
	}
	default {
		if V has TotallyOrderedType then {
			initial(p:%):% == {
				ground? p => p;
				leadingCoefficient(p, mainVariable p);
			}

			univariate(P: UPP)(p: %): P == {
				ground? p => p::P;
				univariate(P)(p, mainVariable p);
			}
		}

		leadingCoefficient(p:%, v:V):% == {
			import from SUP %;
			leadingCoefficient(univariate(SUP %)(p, v));
		}

		coefficient(p:%, v:V, n:Z):% == {
			import from SUP %;
			coefficient(univariate(SUP %)(p, v), n);
		}

		reductum(p:%, v:V):% == {
			import from SUP %;
			multivariate(SUP %)(reductum(univariate(SUP %)(p,v)),v);
		}

		coefficient(p:%, lv:List V, ln:List Z):% == {
			import from MachineInteger;
			assert(#lv = #ln);
			if ~(commutative?$%) then {
				lv := reverse lv;
				ln := reverse ln;
			}
			for v in lv for n in ln repeat p := coefficient(p,v,n);
			p;
		}

		multivariate (P: UPR) (up: P, v: V): % == {
			import from Z;
			zero? degree up => leadingCoefficient(up)::%;
			p: % := 0;
			for cross in terms up repeat {
				(r, d) := cross;
				p := add!(p, term(r, v, d));
			}
			p;
		}   

		multivariate (P:UPP) (up:P, v:V): % == {  
			import from Z, R;
			ground? up => leadingCoefficient up; 
			p: % := 0;
			for cross in terms up repeat {
				(r, d) := cross;
				assert(zero? degree(r, v));
				p := add!(p, r * term(1, v, d));
			}
			p;
		} 

		degrees(p:%): Generator(Cross(V, Z)) == generate {
			for v in variables p repeat yield (v, degree(p, v));
		}

		totalDegree(p:%): Z == {
			local varsp:List(V) := [variables p];
			local td: Z := 0;
			local n: Z;
			for cross in support p repeat {
				(r, m) := cross;
				n := 0;
				for v in varsp repeat n := add!(n, degree(m,v));
				if n > td then td := n;
			}
			td;
		}
	}
}
