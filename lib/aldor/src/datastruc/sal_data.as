---------------------------- sal_data.as ----------------------------------
--
-- This file defines general data structures
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: DataStructureType: Manuel Bronstein; 9/7/2001; created.
+++: General data structures, not necessarily finite or linear.
define DataStructureType: Category == with {
	+++: Tests whether the structure contains no elements.
	empty?: % -> Boolean;
	+++: Releases the memory occupied by the structure.
	free!: % -> ();
}

