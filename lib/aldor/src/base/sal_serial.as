---------------------------- sal_serial.as ---------------------------------
--
-- This file defines serializable types
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: SerializableType: Manuel Bronstein; 1/10/98; created.
+++: Types whose values can be read and written in binary form.
define SerializableType: Category == with {
	+++: Reads a value from the binary reader.
	<<: BinaryReader -> %;
	+++: Writes the value in binary form and returns the writer after the write.
	<<: (BinaryWriter, %) -> BinaryWriter;
}

