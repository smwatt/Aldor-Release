------------------------------ sit_comring.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: CommutativeRing: Manuel Bronstein; 22/11/94; created.
-- Historical documentation: CommutativeRing: Manuel Bronstein; 24/09/96; added
-- exactFactors.
-- Historical documentation: CommutativeRing: Manuel Bronstein; 6/12/96; added
-- karatsubaCutoff.
-- Historical documentation: CommutativeRing: Manuel Bronstein; 6/6/2002; moved quotients
-- to IntegralDomain.
+++: Commutative rings.
define CommutativeRing: Category == Ring with {
	+++: Returns true if unitNormal is canonical in the following sense: if $x = v x'$
	+++: for some unit $v$ and ${\tt unitNormal}(x)$ returns $(y, u, u^{-1})$ and
	+++: ${\tt unitNormal}(x')$ returns $(y', u', u'{}^{-1})$, then $y = y'$.
	+++:
	+++: See unitNormal, unit?.
	canonicalUnitNormal?: Boolean;
	+++: Returns various cutoffs for asymptotically fast algorithms, which are then used for
	+++: structures (e.g. polynomials or matrices) over this ring when the input size is
	+++: greater than the corresponding cutoff. The parameter t denotes the algorithm in
	+++: question and must be one of the CUTOFF__XXX values defined in include/algebrauid.as
	+++:
	+++: If a cutoff is $-1$, then the corresponding algorithm is not used at all over
	+++: this ring. The default value is always $-1$ so you only need to define other
	+++: values if you want particular algorithms to be used over your rings.
	cutoff: MachineInteger -> MachineInteger;
	+++: Returns the unique y such that $x\, y = 1$ if such a y exists, failed otherwise.
	reciprocal: % -> Partial %;
	+++: Returns $(y,u,u^{-1})$ with $x=u y$ and $u$ a unit.
	+++:
	+++: See canonicalUnitNormal?, unit?.
	unitNormal: % -> (%, %, %);
	-- TEMPORARY: CANNOT OVERLOAD (BUG 1272)
	-- unitNormal: (%, %) -> (%, %);
	+++: Returns $(y,u^{-1}z)$ with $x=u y$ and $u$ a unit, using the same
	+++: normalization as unitNormal.
	unitNormalize: (%, %) -> (%, %);
	+++: Returns true if $x$ is a unit, i.e. $x \, y = 1$ for some $y$, false
	+++: otherwise.
	+++:
	+++: See canonicalUnitNormal?, unitNormal.
	unit?: % -> Boolean;
	default {
		canonicalUnitNormal?:Boolean		== false;
		commutative?:Boolean			== true;
		unitNormal(x:%):(%, %, %)		== (x, 1, 1);
		cutoff(t:MachineInteger):MachineInteger	== -1;

		-- TEMPORARY: CANNOT OVERLOAD (BUG 1272)
		-- unitNormal(x:%, z:%):(%, %) == {
		unitNormalize(x:%, z:%):(%, %) == {
			(y, u, uinv) := unitNormal x;	-- x = u y
			(y, uinv * z);
		}

		unit?(x:%):Boolean == {
			import from Partial %;
			~(zero? x or failed? reciprocal x)
		}
	}
}
