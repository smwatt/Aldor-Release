---------------------------- sal_bstruc.as ----------------------------------
--
-- This file defines bounded finite linear structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: BoundedFiniteLinearStructureType: Manuel Bronstein; 16/10/98;
-- created.
+++: Finite linear structures of $T$ whose number of entries is always known.
define BoundedFiniteLinearStructureType(T:Type):Category ==
	Join(BoundedFiniteDataStructureType T,FiniteLinearStructureType T) with{
	if T has InputType then InputType;
	if T has PrimitiveType then PrimitiveType;
	if T has SerializableType then SerializableType;
	if T has PrimitiveType then {
		+++: Searches for $t$ in $a$, returning (found?, i, a.i), with $t=a.i$ when
		+++: found? is true; otherwise $t$ does not occur in $a$.
		linearSearch: (T, %) -> (Boolean, Z, T);
		+++: Searches for $t$ starting at index $n$, ignoring earlier entries. Returns
		+++: (found?, i, a.i), with $t=a.i$ when found? is true; otherwise no match occurs
		+++: at or after $n$.
		linearSearch: (T, %, Z) -> (Boolean, Z, T);
	}
	+++: Lifts $f$ to a mapping that creates a new structure with entries [f(x) for x in
	+++: a].
	map: (T -> T) -> % -> %;
	+++: Lifts $f$ to a mapping that replaces every entry of $a$ by its image,
	+++: modifying the structure in place without copying it.
	map!: (T -> T) -> % -> %;
	default {
		if T has PrimitiveType then {
			linearSearch(t:T, a:%):(Boolean, Z, T) ==
				linearSearch(t, a, firstIndex);

			(a:%) = (b:%):Boolean == {
				import from Z, T;
				#a ~= #b => false;
				for x in a for y in b repeat
					x ~= y => return false;
				true;
			}

			equal?(a:%, b:%, n:Z):Boolean == {
				import from T;
				for x in a for y in b for i in 1..n repeat
					x ~= y => return false;
				true;
			}

		}

		if T has SerializableType then {
			(p:BinaryWriter) << (a:%):BinaryWriter == {
				import from Z, T;
				p := p << #a;		-- write size first
				for t in a repeat p := p << t;
				p;
			}
		}
	}
}
