-------------------------- sit_spfcat0.as ------------------------------
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


macro {
	I == MachineInteger;
	A == PrimitiveArray;
}

-- Historical documentation: SmallPrimeFieldCategory0: Manuel Bronstein; 15/12/98; created.
+++: SmallPrimeFieldCategory0 is the category for prime fields of the form
+++: $ℤ / p ℤ$ where $p ∈ ℤ$ is a machine prime.
define SmallPrimeFieldCategory0: Category == PrimeFieldCategory0 with {
	+++: Converts the machine integer to an element of the field.
	coerce: I -> %;
	+++: Returns the field element as a machine integer.
	machine: % -> I;
	+++: Returns (log, exp, ok?) such that if ok? is true, then exp.i is $g^i$ and log.i
	+++: is $\log_g(i)$ where $g$ is a generator of the multiplicative of the group
	+++: ($g$ is stored in exp.1).
	discreteLogTable: Cross(A I, A I, Boolean);
	default {
		coerce(n:I):%	== { import from Integer; n::Integer::%; }
		machine(a:%):I	== { import from Integer; machine lift a; }

		(port:BinaryWriter) << (a:%):BinaryWriter == {
			import from I;
			port << machine a;
		}

		<< (port:BinaryReader):% == {
			import from I;
			(<< port)@I :: %;
		}

		discreteLogTable:Cross(A I, A I, Boolean) == {
			import from Boolean, I, A I;
			(new 0, new 0, false);
		}
	}
}
