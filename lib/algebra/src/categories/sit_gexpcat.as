------------------------------- sit_gexpcat.as ------------------------------
--
-- gec.as: A basic category for monomial domains looked as addtive monoids.
--
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, UWO and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
------------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: GeneralExponentCategory: Marc Moreno Maza; 11/7/2001; created.
+++: Monomials looked as an additive ordered monoid with a cancellation function and
+++: endowed with an order such that the addition is consistent with this order. By
+++: consistent addition we mean that $a ≥ b$ implies $a + c ≥ b + c$. By a
+++: cancellation function we mean an operation $f$ such that $f(a,b)$ is either
+++: $failed$ or $c$ such that $a = b + c$ holds. Here are two common examples
+++: of this operation. For integers $f(a,b)$ is $a-b$ if $a ≥ b$ and
+++: $failed$ otherwise. For multivariate monomials $f(a,b)$ is $c$ if
+++: $a= bc$ and $failed$ if no such $c$ exists.
+++:
+++: GeneralExponentCategory is meant to implement efficient monomial arithmetic. In
+++: particular, for multivariate monomials with a finite set of variables it is meant to
+++: code exponents with primitive arrays of machine integers. Hence we cannot claim that
+++: every exponent domain belongs to AbelianMonoid. Since we cannot subtract any
+++: exponent to every other, we cannot claim that every exponent domain belongs to
+++: AdditiveType neither, which explains the need for this category.
define GeneralExponentCategory: Category ==
	Join(TotallyOrderedType, ExpressionType) with {
        0: %;
        +: (%, %) -> %;
        add!: (%, %) -> %;
        zero?: % -> Boolean;
	+++: Returns $z$ with $z+y=x$, assuming such a $z$ exists in the additive
	+++: monoid.
	cancel: (%, %) -> %; 
        +++: Tests whether cancellation is possible: true when an element $z$ with
        +++: $z+y=x$ exists in the additive monoid.
        cancel?: (%, %) -> Boolean;
	+++: Returns $z$ with $z+y=x$ when it exists in the additive monoid, or failed
	+++: otherwise.
	cancelIfCan: (%, %) -> Partial %;
        +++: Returns the product $n x$.
        times: (Integer, %) -> %;
}

extend MachineInteger: Join(Parsable, GeneralExponentCategory) == add {
	relativeSize(x:%):MachineInteger== abs x;
	cancel?(x:%, y:%):Boolean	== x >= y;
	cancel(x:%, y:%):%		== x - y;
	cancelIfCan(x:%, y:%):Partial %	== { x < y => failed; [x - y] }

	extree(x:%):ExpressionTree == {
		import from ExpressionTreeLeaf;
		extree leaf(x pretend MachineInteger);
		-- extree leaf x;
	}

	eval(t:ExpressionTreeLeaf):Partial % == {
		import from Integer;
		machineInteger? t => [machineInteger t];
		integer? t => [machine integer t];
		failed;
	}

	eval(op:MachineInteger, args:List ExpressionTree):Partial % == {
		import from ParsingTools %;
		evalArith(op, args);
	}

	times(n:Integer, x:%):% == {
		zero? x => x;
		machine(n) * x;
	}

}

