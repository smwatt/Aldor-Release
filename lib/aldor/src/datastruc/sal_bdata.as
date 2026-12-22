---------------------------- sal_bdata.as ----------------------------------
--
-- This file defines bounded finite data structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: BoundedFiniteDataStructureType: Manuel Bronstein; 16/10/98;
-- created.
+++: Finite structures of $T$ whose number of entries is always known.
define BoundedFiniteDataStructureType(T:Type):Category ==
	Join(CopyableType, DataStructureType) with {
	if T has HashType then HashType;
	if T has OutputType then OutputType;
	+++: Returns the number of entries in the structure.
	#: % -> Z;
	if T has PrimitiveType then {
		+++: Yields every matching pair $(i,x)$ with $t=x$, using equality in $T$.
		+++: Indices count the iteration order of the structure $a$: $1$ denotes the
		+++: first generated element, $2$ the second, and so on.
		findAll: (T, %) -> Generator Cross(Z, T);
	}
	+++: Yields the elements in an order determined by the concrete type, independently of
	+++: its representation. This example sums the elements of an array of machine integers.
	+++:
	+++: ~~~aldor
	+++: sum(a:Array MachineInteger, n:MachineInteger):MachineInteger == {
	+++:     s:MachineInteger := 0;
	+++:     for x in a repeat s := s + x;
	+++:     s;
	+++: }
	+++: ~~~
	generator: % -> Generator T;
	if T has PrimitiveType then {
		+++: Tests whether $t$ is a member of $a$.
		member?: (T, %) -> Boolean;
	}
	default {
		if T has PrimitiveType then {
			findAll(t:T, a:%):Generator Cross(Z, T) == generate {
				import from Z;
				for x in a for i in 1.. repeat {
					if x = t then yield (i, x);
				}
			}

			member?(t:T, a:%):Boolean == {
				for x in a repeat { x = t => return true }
				false;
			}
		}

		if T has HashType then {
			hash(a:%):Z == {
				import from T;
				h:Z := 0;
				for x in a for i in 1.. repeat
					h := h + i * hash x;
				h;
			}
		}
	}
}

