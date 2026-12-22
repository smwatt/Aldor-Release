---------------------------- sal_barray.as ----------------------------------
--
-- This file defines primitive memory blocks, i.e. packed byte-arrays
-- Those arrays are 0-indexed and do not do bound-checking.
--
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: PrimitiveMemoryBlock: Manuel Bronstein; 24/5/2000; created.
+++: Packed byte arrays, $0$-indexed and without bounds checking in release builds.
+++: Debug builds check primitive-memory-block bounds.
PrimitiveMemoryBlock: PrimitiveArrayType Byte with {
	+++: Creates a binary reader with a fresh cursor at the beginning of the block. To read
	+++: successive values, retain and reuse the reader rather than coercing the block for
	+++: every read.
	coerce: % -> BinaryReader;
	+++: Creates a binary writer with a fresh cursor at the beginning of the block. Writes
	+++: modify the underlying bytes. The block does not grow: provide enough space for all
	+++: output, since writing does not protect against overwriting.
	coerce: % -> BinaryWriter;
} == PackedPrimitiveArray Byte add {
	coerce(s:%):BinaryReader	== binaryReader getb! s;
	coerce(s:%):BinaryWriter	== binaryWriter putb! s;

	local putb!(s:%):Byte -> () == {
		import from Z;
		i:Z := 0;
		(b:Byte):() +-> { s.i := b; free i := next i; }
	}

	-- Binary-mode scanning, never send eof, no pushback
	local getb!(s:%):() -> Byte == {
		import from Z;
		i:Z := 0;
		():Byte +-> {
			b := s.i;
			free i := next i;
			b;
		}
	}
}
