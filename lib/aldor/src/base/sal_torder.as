----------------------------- sal_torder.as ----------------------------------
--
-- This file defines totally ordered types
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: TotallyOrderedType: Manuel Bronstein; 28/9/98; created.
+++: Partially ordered types in which every pair $x≠ y$ is comparable.
define TotallyOrderedType:Category == PartiallyOrderedType with {
	+++: Returns a negative integer when $a<b$, zero when $a=b$, and a positive
	+++: integer when $a>b$.
	compare: (%, %) -> MachineInteger;
	+++: Returns the larger argument.
	max: (%, %) -> %;
	+++: Returns the smaller argument.
	min: (%, %) -> %;
	default {
		(a:%) > (b:%):Boolean	== ~(a <= b);
		(a:%) >= (b:%):Boolean	== ~(a < b);
		max(a:%, b:%):%		== { a < b => b; a };
		min(a:%, b:%):%		== { a < b => a; b };

		compare(a:%, b:%):MachineInteger == {
			a = b => 0;
			a < b => 0-1;
			1;
		}
	}
}

