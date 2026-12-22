---------------------------- sal_fstruc.as ----------------------------------
--
-- This file defines finite linear structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: FiniteLinearStructureType: Manuel Bronstein; 16/10/98;
-- created.
+++: Finite linear structures of $T$.
define FiniteLinearStructureType(T:Type):Category == LinearStructureType T with{
	+++: Creates the structure $[t_1,…,t_n]$.
	bracket: Tuple T -> %;
	+++: An empty structure.
	empty: %;
	+++: Creates $n$ entries, all set to $x$. The size $n$ must be nonnegative.
	new: (MachineInteger, T) -> %;
}
