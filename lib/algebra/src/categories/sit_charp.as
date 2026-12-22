------------------------------- sit_charp.as ----------------------------------
-- Copyright (c) Manuel Bronstein 1994
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1994-97
-------------------------------------------------------------------------------

#include "algebra"

macro {
	MZ == MachineInteger;
	Z  == Integer;
}

#include "sit_power"


-- Historical documentation: FiniteCharacteristic: Manuel Bronstein; 22/11/94; created.
+++: Finite characteristic rings.
define FiniteCharacteristic: Category == Ring with {
	+++: Returns $x^p$, where $p$ is the characteristic of the ring.
	pthPower: % -> %;
	+++: Returns $x^p$, where $p$ is the characteristic.
	+++: pthPower! does not make a copy of $x$, which is therefore
	+++: modified after the call. It is unsafe to use the variable $x$
	+++: after the call, unless it has been assigned to the result
	+++: of the call, as in `x := pthPower! x`.
	pthPower!: % -> %;
	default {
		pthPower!(a:%):% == pthPower a;

		(a:%)^(n:Integer):% ==
			pExponentiation(a,
				n)$PthPowering(% pretend FiniteCharacteristic);
	}
}
