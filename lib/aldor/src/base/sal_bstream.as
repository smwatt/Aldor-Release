---------------------------- sal_bstream.as ---------------------------------
--
-- This file defines binary read/write streams
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: BinaryReader: Manuel Bronstein; 1/10/98; created.
-- Historical documentation: BinaryWriter: Manuel Bronstein; 8/12/98; created.
+++: Binary input streams.
+++: The options extension supplies a table of global binary-input options for
+++: serialization readers.
BinaryReader: with {
	+++: The standard binary input stream.
	bin: %;
	+++: Creates a binary input stream whose read callback $f()$ supplies one byte.
	binaryReader: (() -> Byte) -> %;
	-- options is provided by an extension in ald_symtab.as
	+++: Reads and returns one byte. Some streams return Byte.eof at end of file.
	read!: % -> Byte;
} == add {
	macro Rep == (() -> Byte);

	import {
		fiFgetc: Pointer -> Z;
		stdinFile: () -> Pointer;
	} from Foreign C;

	binaryReader(f:() -> Byte):%	== per f;
	local getc(s:Pointer)():Byte	== lowByte fiFgetc s;
	read!(s:%):Byte			== rep(s)();
	local creader(s:Pointer):%	== per getc s;
	bin:%				== creader stdinFile();
}


+++: Binary output streams.
+++: The options extension supplies a table of global binary-output options for
+++: serialization writers.
BinaryWriter: with {
	+++: The standard binary error stream.
	berr: %;
	+++: The standard binary output stream.
	bout: %;
	+++: Creates a binary writer using $f(c)$ to write a byte. Flushing this writer has
	+++: no effect.
	binaryWriter: (Byte -> ()) -> %;
	+++: Creates a binary writer using $f(c)$ to write a byte and $g()$ to flush.
	binaryWriter: (Byte -> (), () -> ()) -> %;
	+++: Writes all buffered output and returns the writer. It has no effect on an
	+++: unbuffered writer such as berr.
	flush!: % -> %;
	-- options is provided by an extension in ald_symtab.as
	+++: Writes byte $c$ to stream $s$.
	write!: (Byte, %) -> ();
} == add {
	Rep == Record(write: Byte -> (), flush: () -> ());

	import {
		fiFflush: Pointer -> ();
		-- TEMPO: NEEDS A TYPE FOR C-int
		fiFputc: (Z, Pointer) -> Z;
		-- fputc: (CInteger, Pointer) -> CInteger;
		stderrFile: () -> Pointer;
		stdoutFile: () -> Pointer;
	} from Foreign C;

	local cwriter(s:Pointer):% == {
		import from Rep;
		per [put! s, flush s];
	}

	local put!(s:Pointer)(c:Byte):()== fiFputc(c::Z, s);
	local flush(s:Pointer)():()	== fiFflush s;
	write!(c:Byte, s:%):()		== { import from Rep; rep(s).write(c); }
	local nop():()			== {};
	binaryWriter(f:Byte -> ()):%	== binaryWriter(f, nop);
	berr:%				== cwriter stderrFile();
	bout:%				== cwriter stdoutFile();

	flush!(s:%):% == {
		import from Rep;
		rep(s).flush();
		s;
	}

	binaryWriter(f:Byte -> (), g:() -> ()):% == {
		import from Rep;
		per [f, g];
	}
}
