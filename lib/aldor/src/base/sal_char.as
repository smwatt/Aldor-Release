---------------------------- sal_char.as ---------------------------------
--
-- This file adds I/O and serialization to Character
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

-- Boolean is extended in this file, so don't import it
#assert DoNotImportBoolean

#include "aldor"

macro Z == MachineInteger;

-- characters are read and written the same way, whether in text or binary
-- Historical documentation: Character: Manuel Bronstein; 1/10/98; created.
+++: Machine characters.
+++: The char operation returns the character for a numeric code; ord returns a
+++: character's code.
+++: The digit? predicate recognizes '0' through '9'; letter? recognizes 'a' through 'z'
+++: or 'A' through 'Z'; space? recognizes a space or tab.
+++: The constants eof, newline, null and tab denote the end-of-file, newline,
+++: zero-terminator and tab characters respectively.
+++: The lower and upper operations convert a character to lower and upper case
+++: respectively.
extend Character:
	Join(SerializableType, InputType, OutputType, HashType, PackableType,
		TotallyOrderedType) == add {
	import from Byte;
	<< (p:TextReader):%			== read! p;
	<< (p:BinaryReader):%			== read!(p)::%;
	(p:TextWriter) << (x:%):TextWriter	== { write!(x, p); p }
	(p:BinaryWriter) << (x:%):BinaryWriter	== { write!(x::Byte, p); p }
	hash(x:%):MachineInteger		== ord x;
	compare(a:%, b:%):MachineInteger	== ord(a) - ord(b);

	import from Machine;
	import {
		ArrNew: (Char, SInt) -> Arr;
		ArrElt: (Arr,  SInt) -> Char;
		ArrSet: (Arr,  SInt, Char) -> Char;
	} from Builtin;

	getPackedArray(a:Pointer, n:Z):% == ArrElt(a pretend Arr, n::SInt)::%;

	newPackedArray(n:Z):Pointer == {
		AGAT("pkcharnew", n);
		ArrNew(null::Char, n::SInt) pretend Pointer;
	}

	setPackedArray!(a:Pointer, n:Z, c:%):() == 
		ArrSet(a pretend Arr, n::SInt, c::Char);

	-- TEMPORARY (BUG1182) DEFAULTS DON'T INLINE WELL
	(a:%) > (b:%):Boolean	== ~(a <= b);
	(a:%) >= (b:%):Boolean	== ~(a < b);
}

-- read/write T/F in text, 1/0 in binary (1 byte)
extend Boolean:Join(SerializableType, InputType, OutputType) == add {
	import from Byte, Character, MachineInteger;

	(p:TextWriter) << (x:%):TextWriter	== p << char({ x => 84; 70 });
	(p:BinaryWriter) << (x:%):BinaryWriter	== p << lowByte({ x => 1; 0 });

	<< (p:TextReader):% == {
		local c:Character;
		(c := << p) = char 70 => false;
		assert(c = char 84);
		true;
	}

	<< (p:BinaryReader):% == {
		zero?(n := (<< p)@Byte :: MachineInteger) => false;
		assert(n = 1);
		true;
	}
}

