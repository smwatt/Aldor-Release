---------------------------- sal_tstream.as ---------------------------------
--
-- This file defines text read/write streams
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	Z == MachineInteger;
}


-- Historical documentation: TextReader: Manuel Bronstein; 1/10/98; created.
-- Historical documentation: TextWriter: Manuel Bronstein; 28/9/98; created.
+++: Text input streams.
+++: The options extension supplies global text-input options that input operations can
+++: query.
TextReader: with {
	-- options is provided by an extension in ald_symbol.as
	+++: Pushes character $c$ back onto stream $s$. One character of pushback is
	+++: guaranteed; repeated pushbacks without intervening reads or positioning may fail.
	push!: (Ch, %) -> ();
	+++: Reads and returns one character, or Character.eof at end of file.
	read!: % -> Ch;
	+++: Skips characters until $c$ is read, returning $c$ or Character.eof. The
	+++: readUntil! extension also stores the preceding characters in a StringBuffer.
	skipUntil!: (%, Ch) -> Ch;
	+++: Skips characters while the predicate is true, returning the first character for
	+++: which it is false or Character.eof. The readWhile! extension also stores the
	+++: preceding characters in a StringBuffer.
	skipWhile!: (%, Ch -> Boolean) -> Ch;
	+++: The standard text input stream.
	stdin: %;
	+++: Creates a reader using $f()$ to read one character and $g(c)$ to push a
	+++: character back. Callbacks can wrap an existing reader to customize its behavior.
	+++: This example counts the characters and lines read, updating the count again on
	+++: pushback.
	+++:
	+++: ~~~aldor
	+++: macro COUNT == Record(chars:MachineInteger, lines:MachineInteger);
	+++:
	+++: counter(rd:TextReader, ct:COUNT):TextReader == {
	+++:       ct.chars := ct.lines := 0;    -- initialize counts to 0
	+++:       textReader(readAndCount!(rd, ct), pushAndCount!(rd, ct));
	+++: }
	+++:
	+++: local readAndCount!(rd:TextReader, ct:COUNT)():Character == {
	+++:       c := read! rd;
	+++:       if c ~= eof then ct.chars := next(ct.chars);
	+++:       if c = newline then ct.lines := next(ct.lines);
	+++:       c;
	+++: }
	+++:
	+++: local pushAndCount!(rd:TextReader, ct:COUNT)(c:Character):() == {
	+++:       if c ~= eof then ct.chars := prev(ct.chars);
	+++:       if c = newline then ct.lines := prev(ct.lines);
	+++:       push!(c, rd);
	+++: }
	+++: ~~~
	+++:
	+++: ~~~aldor
	+++: cnt:COUNT := [0, 0];
	+++: countin := counter(stdin, cnt);
	+++: ~~~
	+++:
	+++: The resulting countin reader reads from stdin while updating cnt.
	textReader: (() -> Ch, Ch -> ()) -> %;
} == add {
	Rep == Record(read: () -> Ch, push: Ch -> ());

	import {
		fiFgetc: Pointer -> Z;
		-- TEMPO: NEEDS A TYPE FOR C-int
		-- ungetc: (CInteger, Pointer) -> CInteger;
		lungetc: (Z, Pointer) -> Z;
		stdinFile: () -> Pointer;
	} from Foreign C;

	local getc(s:Pointer)():Ch	== char fiFgetc s;
	local pbak(s:Pointer)(c:Ch):()	== lungetc(ord c, s);
	read!(s:%):Ch			== { import from Rep; rep(s).read(); }
	push!(c:Ch, s:%):()		== { import from Rep; rep(s).push(c); }

	skipUntil!(s:%, stop:Ch):Ch ==
		skipWhile!(s, (c:Ch):Boolean +-> c ~= stop);

	skipWhile!(s:%, skip?: Ch -> Boolean):Ch == {
		c := read! s;
		while c ~= eof and skip? c repeat c := read! s;
		c;
	}

	textReader(f:() -> Ch, g:Ch -> ()):% == {
		import from Rep;
		per [f, g];
	}

	local creader(s:Pointer):% == {
		import from Rep;
		per [getc s, pbak s];
	}

	stdin:%				== creader stdinFile();
}


+++: Text output streams.
+++: The options extension supplies global text-output options that output operations can
+++: query.
TextWriter: with {
	+++: Writes all buffered output and returns the writer. It has no effect on an
	+++: unbuffered writer such as stderr.
	flush!: % -> %;
	-- options is provided by an extension in ald_symbol.as
	+++: The standard text error stream.
	stderr: %;
	+++: The standard text output stream.
	stdout: %;
	+++: Creates a text writer using $f(c)$ to write one character. Flushing this writer
	+++: has no effect.
	textWriter: (Ch -> ()) -> %;
	+++: Creates a text writer using $f(c)$ to write one character and $g()$ to flush.
	textWriter: (Ch -> (), () -> ()) -> %;
	+++: Writes character $c$ to stream $s$.
	write!: (Ch, %) -> ();
} == add {
	Rep == Record(write: Ch -> (), flush: () -> ());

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
		per [putc! s, flush s];
	}

	local putc!(s:Pointer)(c:Ch):()	== fiFputc(ord c, s);
	local flush(s:Pointer)():()	== fiFflush s;
	write!(c:Ch, s:%):()		== { import from Rep; rep(s).write(c); }
	local nop():()			== {};
	textWriter(f:Ch -> ()):%	== textWriter(f, nop);
	stderr:%			== cwriter stderrFile();
	stdout:%			== cwriter stdoutFile();

	flush!(s:%):% == {
		import from Rep;
		rep(s).flush();
		s;
	}

	textWriter(f:Ch -> (), g:() -> ()):% == {
		import from Rep;
		per [f, g];
	}
}

