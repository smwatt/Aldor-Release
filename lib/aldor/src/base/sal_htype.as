----------------------------- sal_htype.as ----------------------------------
--
-- This file defines hashable types
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 24-06-99
-- Logiciel Salli ©INRIA 1999, dans sa version du 24/06/1999
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: HashType: Manuel Bronstein; 24/6/99; created.
+++: Types equipped with a hash function.
define HashType: Category == PrimitiveType with {
	+++: Returns a machine-integer hash value for the argument.
	hash: % -> MachineInteger;
}

