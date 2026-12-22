---------------------------- sal_ddata.as ----------------------------------
--
-- This file defines dynamic bounded finite data structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: DynamicDataStructureType: Manuel Bronstein; 9/7/2001; created.
+++: Finite structures whose entries of type $T$ can be inserted and removed
+++: dynamically.
define DynamicDataStructureType(T:Type):Category ==
	BoundedFiniteDataStructureType T with {
	+++: Adds $t$ to $a$ and returns a new structure.
	insert: (T, %) -> %;
	+++: Adds $t$ to $a$ in place and returns the modified structure.
	insert!: (T, %) -> %;
	if T has PrimitiveType then {
		+++: Removes the first occurrence of $t$ from $a$ and returns a new structure.
		remove: (T, %) -> %;
		+++: Removes the first occurrence of $t$ from $a$ in place and returns the
		+++: modified structure.
		remove!: (T, %) -> %;
		+++: Removes every occurrence of $t$ from $a$ and returns a new structure.
		removeAll: (T, %) -> %;
		+++: Removes every occurrence of $t$ from $a$ in place and returns the modified
		+++: structure.
		removeAll!: (T, %) -> %;
	}
	default {
		insert!(t:T, a:%):% == insert(t, a);

		if T has PrimitiveType then {
			remove!(t:T, a:%):%	== remove(t, a);
			removeAll!(t:T, a:%):%	== removeAll(t, a);
		}
	}
}

