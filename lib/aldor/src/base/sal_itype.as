---------------------------- sal_itype.as ---------------------------------
--
-- This file defines readable objects
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: InputType: Manuel Bronstein; 1/10/98; created.
+++: Types whose values can be read from text readers.
define InputType: Category == with {
	+++: Reads a value from the text reader.
	<<: TextReader -> %;
}

