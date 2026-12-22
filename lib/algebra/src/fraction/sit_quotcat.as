------------------------ quotcat.as ---------------------------
-- Copyright (c) Laurent Bernardin 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FractionCategory: Laurent Bernardin; 1/12/94; created.
-- Historical documentation: FractionCategory: Manuel Bronstein; 25/5/95; extracted the
-- category from the type in order to create RationalCategory.
-- Historical documentation: FractionCategory: Manuel Bronstein; 21/9/95; added
-- UnivariateGcdRing and gcd lifting.
-- Historical documentation: FractionCategory: Manuel Bronstein; 21/3/96; made it category
-- of subrings.
+++: FractionCategory R is the category of subrings of the fraction field of R.
define FractionCategory(R: IntegralDomain): Category ==
	Join(DifferentialExtension R, Algebra R, LinearAlgebraRing) with {
--	if R has OrderedRing then OrderedRing;
	if R has CharacteristicZero then CharacteristicZero;
	if R has FiniteCharacteristic then FiniteCharacteristic;
	if R has Specializable then Specializable;
	if R has UnivariateGcdRing then UnivariateGcdRing;
	if R has RationalRootRing then RationalRootRing;
	if R has FactorizationRing then FactorizationRing;
	+++: Returns the denominator of the fraction.
	denominator:	% -> R;
	+++: Returns the numerator of the fraction.
	numerator:	% -> R;
	+++: Normalize $x$ as much as possible given the category of $R$.
	+++:
	+++: $x$ denotes a fraction.
	normalize:	% -> %;
	default {
		extree(a:%):ExpressionTree == {
			import from R, List ExpressionTree;
			zero? a => extree(0@R);
			tnum := extree numerator a;
			one? denominator a => tnum;
			tden := extree denominator a;
			-- move the minus sign out of the numerator to the front
			negative? tnum => {
				t := ExpressionTreeQuotient [negate tnum, tden];
				ExpressionTreeMinus [t];
			}
			ExpressionTreeQuotient [tnum, tden];
		}

		if R has Specializable then {
			macro IID == (Image pretend IntegralDomain);

			specialization(Image:CommutativeRing):_
				PartialFunction(%,Image) == {
				import from PartialFunction(R, Image);
				import from Image, Partial Image;
				intdom? := Image has IntegralDomain;
				f := partialMapping(specialization(Image)$R);
				intdom? =>
					partialFunction((x:%):Partial(Image)+->{
						failed?(n := f numerator x) or
						failed?(d := f denominator x) or
						zero?(r := retract d) => failed;
						exactQuotient(retract n, r)$IID;
					});
				partialFunction((x:%):Partial(Image)+->{
					failed?(n := f numerator x) or
					failed?(d := f denominator x) or
					failed?(r1 := reciprocal retract d) =>
									failed;
					[retract(n) * retract(r1)];
				});
			}
		}
	}
}		
