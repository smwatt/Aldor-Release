------------------------------ sal_oarith.as ---------------------------------
--
-- Types with a total order and the basic arithmetic operations
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: OrderedArithmeticType: Manuel Bronstein; 26/8/99; created.
+++: Ordered types with the standard arithmetic operations.
define OrderedArithmeticType:Category ==
	Join(ArithmeticType, TotallyOrderedType) with {
	+++: Returns the norm $|x|$.
	abs: % -> %;
	+++: Returns $1$ for $x>0$, $0$ for $x=0$, and $-1$ for $x<0$.
	sign: % -> MachineInteger;
	default {
		abs(a:%):% == { a < 0 => -a; a }

		compare(a:%, b:%):MachineInteger == {
			sa := sign a; sb := sign b;
			sa = sb => {
				zero? sa => 0;
				sign(a - b);
			}
			sa - sb;
		}

		sign(a:%):MachineInteger == {
			zero? a => 0;
			a < 0 => 0-1;
			1;
		}

	}
}

