---------------------------- sal_lstruc.as ----------------------------------
--
-- This file defines linear structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: LinearStructureType: Manuel Bronstein; 28/9/98; created.
+++: Linear structures of entries of type $T$.
define LinearStructureType(T:Type): Category == DataStructureType with {
	+++: Creates a structure from every generated element, preserving generation order.
	bracket: Generator T -> %;
	+++: Returns the entry at index $n$. Indices follow the concrete type's firstIndex: a
	+++: zero-based index $n$ denotes element $n+1$, while a one-based index $n$
	+++: denotes element $n$. Bounds checking depends on the concrete type.
	apply: (%, Z) -> T;
	+++: The index of the first entry.
	firstIndex: Z;
	+++: Sets the entry at index $n$ to $x$ and returns $x$. Indices follow the
	+++: concrete type's firstIndex, and bounds checking depends on the concrete type.
	set!: (%, Z, T) -> T;
	if T has PrimitiveType then {
		+++: Tests whether the first $n$ entries of $a$ and $b$ are equal. The count
		+++: $n$ must be nonnegative, and both structures must contain at least $n$
		+++: entries.
		equal?: (%, %, Z) -> Boolean;
	}
}

