------------------------------ sal_arith.as ---------------------------------
--
-- Types with the most basic arithmetic operations
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: AdditiveType: Manuel Bronstein; 8/11/99; created.
-- Historical documentation: ArithmeticType: Manuel Bronstein; 28/9/98; created.
+++: Types supporting addition and subtraction.
define AdditiveType:Category == PrimitiveType with {
	+++: The additive identity $0$.
	0: %;
	+++: Returns the sum $x+y$.
	+: (%, %) -> %;
	+++: Returns the additive opposite of $x$.
	-: % -> %;
	+++: Returns the difference $x-y$.
	-: (%, %) -> %;
	+++: Returns $x+y$. The first argument may be destroyed or reused; it must be locally
	+++: allocated and must not share storage with other elements. Operations may create
	+++: aliases.
	add!: (%, %) -> %;
	+++: Returns the additive opposite of $x$. The first argument may be destroyed or
	+++: reused; it must be locally allocated and must not share storage with other
	+++: elements. Operations may create aliases.
	minus!:% -> %;
	+++: Returns $x-y$. The first argument may be destroyed or reused; it must be locally
	+++: allocated and must not share storage with other elements. Operations may create
	+++: aliases.
	minus!:(%, %) -> %;
	+++: Tests $x=0$ using this type's equality semantics.
	zero?: % -> Boolean;
	default {
		local copy?:Boolean	== % has CopyableType;
		(a:%) - (b:%):%		== a + (-b);
		zero?(a:%):Boolean	== a = 0;
		minus!(a:%):%		== -a;
		minus!(a:%, b:%):%	== a - b;

		add!(a:%, b:%):% == {
			zero? a => { copy?=>copy(b)$(% pretend CopyableType);b }
			a + b;
		}
	}
}


+++: Types supporting the standard arithmetic operations.
define ArithmeticType:Category == AdditiveType with {
	+++: The multiplicative identity $1$.
	1: %;
	+++: Returns the product $x y$.
	*: (%, %) -> %;
	+++: Returns $x$ to the machine-integer power $n$.
	^: (%, MachineInteger) -> %;
	+++: Indicates whether multiplication is commutative.
	commutative?: Boolean;
	+++: Tests $x=1$ using this type's equality semantics.
	one?: % -> Boolean;
	+++: Returns the product $x y$. The first argument may be destroyed or reused; it
	+++: must be locally allocated and must not share storage with other elements.
	+++: Operations may create aliases.
	times!:(%, %) -> %;
	default {
		local copy?:Boolean	== % has CopyableType;
		one?(a:%):Boolean	== a = 1;

		times!(a:%, b:%):% == {
			one? a => { copy?=>copy(b)$(% pretend CopyableType);b }
			a * b;
		}
	}
}

