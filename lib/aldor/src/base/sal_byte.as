---------------------------- sal_byte.as ---------------------------------
--
-- This file adds I/O and serialization to Byte
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;

-- bytes are read and written the same way, whether in text or binary
-- the extensions to InputType and OutputType are done later after machine-int
-- Historical documentation: Byte: Manuel Bronstein; 8/12/98; created.
+++: Machine bytes.
+++: A byte can be converted to a MachineInteger or Character, and a Character can be
+++: converted to a byte.
+++: The eof constant is the end-of-file marker.
+++: The lowByte operation extracts the low byte of a machine integer.
extend Byte:Join(HashType, SerializableType, PackableType) == add {
	<< (p:BinaryReader):%			== read! p;
	(p:BinaryWriter) << (x:%):BinaryWriter	== { write!(x, p); p }
	hash(x:%):MachineInteger		== x::MachineInteger;

	import from Machine;
	import {
		ArrNew: (XByte, SInt) -> Arr;
		ArrElt: (Arr,  SInt) -> XByte;
		ArrSet: (Arr,  SInt, XByte) -> XByte;
	} from Builtin;

	getPackedArray(a:Pointer, n:Z):% == ArrElt(a pretend Arr, n::SInt)::%;

	newPackedArray(n:Z):Pointer == {
		AGAT("pkbytenew", n);
		ArrNew(eof::XByte, n::SInt) pretend Pointer;
	}

	setPackedArray!(a:Pointer, n:Z, c:%):() == 
		ArrSet(a pretend Arr, n::SInt, c::XByte);
}

