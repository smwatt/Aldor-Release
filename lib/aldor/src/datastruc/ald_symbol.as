------------------------------- sit_symbol.as ----------------------------------
--
-- Symbols, i.e. read-only strings with O(1) comparison
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "aldor"


macro {
	Z	== MachineInteger;
	PZ	== Record(cnt:Z);
	H	== HashTable(String, String);
}

-- Historical documentation: Symbol: Manuel Bronstein; 30/6/99; created.
+++: Read-only strings with constant-time comparison.
Symbol: Join(HashType, InputType, OutputType, SerializableType) with {
	+++: Converts the string to a symbol.
	-:  String -> %;
	+++: Returns a fresh copy of the symbol name. Modifying that string does not change the
	+++: symbol.
	name: % -> String;
	+++: Creates a new symbol.
	new: () -> %;
} == add {
	Rep == String;

	-- This hash-table makes this type non-reentrant
	local stable:H		== table();
	local enter(s:String):%	== { stable.s := s; per s }
	local root:String	== "%v";
	local buffer:String	== { import from Z; new 21 } -- enough for 2^64
	local counter:PZ	== { import from Z; [0] }
	name(s:%):String	== { import from String; copy rep s }
	(s:%) = (t:%):Boolean	== { import from Pointer; address s = address t}
	<< (p:TextReader):%	== { import from String; -(<< p); }
	<< (p:BinaryReader):%	== { import from String; -(<< p); }
	(p:TextWriter) << (s:%):TextWriter	== { import from Rep;p << rep s}
	(p:BinaryWriter) << (s:%):BinaryWriter	== { import from Rep;p << rep s}
	local address(s:%):Pointer		== s pretend Pointer;

	-- use address-based hashing in order to speed-up symbol-table lookup
	hash(s:%):Z		== { import from Pointer; address(s)::Z }

	new():% == {
		import from TextWriter, String, Partial String;
		import from H, Z, PZ, Character;
		for c in next(counter.cnt).. repeat {
			buffer::TextWriter << c << null;
			s := root + buffer;
			failed? find(s, stable) => {
				counter.cnt := c;
				return enter s;
			}
		}
		never;
	}

	-(s:String):% == {
		import from H, Partial String;
		failed?(u := find(s, stable)) => enter copy s;
		per retract u;
	}

}

#if ALDORTEST
#include "aldor"
#include "aldortest"

local symbolInterningOK?(): Boolean == {
    import from Symbol, String;
    a: Symbol := -"x";
    b: Symbol := -"x";
    c: Symbol := -"y";
    a = b and ~(a = c);
}

stdout << "Testing imported extension..." << endnl;
stdout << (if symbolInterningOK?() then "OK" else "FAIL") << endnl;
#endif
