---------------------------- sal_ckarray.as ----------------------------------
--
-- This file defines arrays with base-translations.
-- Those arrays are 0-indexed and carry-out bound-checking.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z  == MachineInteger;


-- Historical documentation: CheckingArray: Manuel Bronstein; 12/04/2000; created.
+++: Arrays of $T$, $0$-indexed with bounds checking. Out-of-range apply and set!
+++: operations raise ArrayException.
CheckingArray(T:Type): ArrayType(T, PrimitiveArray T) == Array T add {
	apply(x:%, n:Z):T == {
		import from PrimitiveArray T;
		n < 0 or n >= #x => throw ArrayException;
		data(x).n;
	}

	set!(x:%, n:Z, y:T):T == {
		import from PrimitiveArray T;
		n < 0 or n >= #x => throw ArrayException;
		data(x).n := y;
	}
}

