----------------------------- sit_umonom.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


macro {
	Z == Integer;
	TREE == ExpressionTree;
}

-- Historical documentation: UnivariateMonomial: Manuel Bronstein; 20/5/94; created.
+++: This type implements univariate monomials with coefficients in R.
+++:
+++: $R$ denotes coefficients of the monomials. $x$ denotes the variable name
+++: (optional).
UnivariateMonomial(R:Join(ArithmeticType, ExpressionType), var:Symbol == new()):
	ExpressionType with {
	+++: Returns p as an expression tree using t as root variable name.
	+++:
	+++: $p$ denotes a monomial. $t$ denotes an expression tree.
	apply: (%, TREE) -> TREE;
	+++: Returns the coefficient of $p$, i.e. $c$ where $p = c\; x^n$.
	+++:
	+++: See degree, setCoefficient!.
	+++:
	+++: $p$ denotes a monomial.
	coefficient: % -> R;
	+++: Returns the degree of $p$, i.e. $n$ where $p = c\; x^n$.
	+++:
	+++: See coefficient.
	+++:
	+++: $p$ denotes a monomial.
	degree: % -> Z;
	+++: Returns the map taking $p=a x^n$ to $f(a)x^n$.
	map: (R -> R) -> % -> %;
	+++: Returns the map taking $p=a x^n$ to $f(a)x^n$, modifying the argument in
	+++: place without making a copy.
	map!: (R -> R) -> % -> %;
	+++: Returns the monomial $c\; x^n$.
	+++:
	+++: $n$ denotes an exponent.
	monomial: (R, Z) -> %;
	if R has FiniteCharacteristic then {
                +++: Returns $p^{\mbox{characteristic}}$.
        	pthPower: % -> %;
                +++: Returns $p^{\mbox{characteristic}}$ without copying the input.
                +++: Use the returned value after the call, as in the following example.
                +++:
                +++: ~~~aldor
                +++: p := pthPower! p
                +++: ~~~
        	pthPower!: % -> %;
	}
	+++: Sets the coefficient of $p$ to $c$,i.e. changes $p = d\; x^n$ into
	+++: $c\; x^n$
	+++:
	+++: Returns the new coefficient $c$.
	+++:
	+++: See coefficient.
	+++:
	+++: $p$ denotes a monomial.
	setCoefficient!: (%, R) -> R;
	+++: Sets the degree of $p$ to $n$,i.e. changes $p = c\; x^m$ into $c\; x^n$
	+++:
	+++: Returns the new degree $n$.
	+++:
	+++: See degree.
	+++:
	+++: $p$ denotes a monomial. $n$ denotes an exponent.
	setDegree!: (%, Z) -> Z;
} == add {
	Rep == Record(coef:R, expt:Z);
	import from Rep;

	local evar:TREE				== extree var;
	monomial(c:R, n:Z):%			== { assert(n>=0); per [c, n]; }
	coefficient(t:%):R     			== rep(t).coef;
	degree(t:%):Z    	  		== rep(t).expt;
	setDegree!(t:%, n:Z):Z			== rep(t).expt := n;
	setCoefficient!(t:%, c:R):R		== rep(t).coef := c;
	extree(p:%):TREE			== p evar;
	map(f:R -> R)(p:%):%	== monomial(f coefficient p, degree p);
	map!(f:R -> R)(p:%):%	== { setCoefficient!(p, f coefficient p); p }

	apply(p:%, t:TREE):TREE == {
		import from R, List TREE;
		zero?(c := coefficient p) => extree c;
		d := degree p;
		negative?(tc := extree c) =>
			ExpressionTreeMinus [tree(c ~= -1, negate tc, d, t)];
		tree(c ~= 1, tc, d, t);
	}

	local tree(tims?:Boolean, c:TREE, n:Z, t:TREE):TREE == {
		import from R, List TREE;
		zero? n => c;
		if n > 1 then t := ExpressionTreeExpt [t, extree n];
		tims? => ExpressionTreeTimes [c, t];
		t;
	}

	(u:%) = (v:%):Boolean == {
		degree u = degree v and coefficient u = coefficient v;
	}

	if R has FiniteCharacteristic then {
		pthPower(p:%):% ==
			monomial(pthPower(coefficient p)$R,
					characteristic$R * degree p);

		pthPower!(p:%):% == {
			rec := rep p;
			rec.coef := pthPower(rec.coef)$R;
			rec.expt := characteristic$R * rec.expt;
			p;
		}
	}
}

#if ALDORTEST
---------------------- test umonom.as --------------------------
#include "algebra"
#include "aldortest"

macro {
        Z == Integer;
	F == SmallPrimeField 11;
        M == UnivariateMonomial;
}

local double(a:Z):Z == a + a;

local degree():Boolean == {
        import from Z, M Z;
        p := monomial(2, 3);
	q := map(double)(p);
        degree p = 3 and coefficient p = 2 and
		degree q = degree p and coefficient q = 4;
}

local pthpower():Boolean == {
        import from MachineInteger, Z, F, M F;

        p := monomial(2*1, 3);
	q := pthPower p;
	degree p = 3 and coefficient p = 2*1 and
		degree q = characteristic$F * degree p
			and coefficient q = coefficient p;
}

stdout << "Testing umonom..." << endnl;
aldorTest("degree", degree);
aldorTest("pthpower", pthpower);
stdout << endnl;
#endif

