---------------------------- sal_ckmembk.as ----------------------------------
--
-- This file defines memory blocks, i.e. packed byte-arrays
-- Those arrays are 0-indexed and carry-out bound-checking.
--
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z  == MachineInteger;


-- Historical documentation: CheckingMemoryBlock: Manuel Bronstein; 24/5/2000; created.
+++: Packed byte arrays, $0$-indexed with bounds checking. Out-of-range apply and set!
+++: operations raise ArrayException.
CheckingMemoryBlock: ArrayType(Byte, PrimitiveMemoryBlock) == MemoryBlock add {
	apply(x:%, n:Z):Byte == {
		import from PrimitiveMemoryBlock;
		n < 0 or n >= #x => throw ArrayException;
		data(x).n;
	}

	set!(x:%, n:Z, y:Byte):Byte == {
		import from PrimitiveMemoryBlock;
		n < 0 or n >= #x => throw ArrayException;
		data(x).n := y;
	}
}

