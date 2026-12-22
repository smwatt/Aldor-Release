------------------------------- sal_file.as ----------------------------------
--
-- This file provides an interface to the C FILE* type
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel libaldor (c) INRIA 1998
-----------------------------------------------------------------------------

#include "aldor"


macro {
	Ch == Character;
	Z  == MachineInteger;
}

-- Historical documentation: File: Manuel Bronstein; 14/10/98; created.
-- Historical documentation: File: Manuel Bronstein; 21/10/99; added exceptions.
-- Historical documentation: File: Manuel Bronstein; 23/6/2003; replaced mktemp by mkstemp
-- in uniqueName.
-- Historical documentation: File: Manuel Bronstein; 2/12/2003; added position and various
-- setPosition!.
-- Historical documentation: FileException: Manuel Bronstein; 21/10/99; created.
-- Historical documentation: FileExceptionType: Manuel Bronstein; 21/10/99; created.
+++: Operating-system files.
File: with {
	+++: Closes the file, returning $0$ on success and the C errno value on error.
	close!: % -> Z;
	+++: Creates a text reader for the file. The file must be open in a compatible mode.
	+++: Coercion allocates a stream but does not reset the file position; retain and reuse
	+++: the stream when practical.
	coerce: % -> TextReader;
	+++: Creates a text writer for the file. The file must be open in a compatible mode.
	+++: Coercion allocates a stream but does not reset the file position; retain and reuse
	+++: the stream when practical.
	coerce: % -> TextWriter;
	+++: Creates a binary reader for the file. The file must be open in a compatible mode.
	+++: Coercion allocates a stream but does not reset the file position; retain and reuse
	+++: the stream when practical.
	coerce: % -> BinaryReader;
	+++: Creates a binary writer for the file. The file must be open in a compatible mode.
	+++: Coercion allocates a stream but does not reset the file position; retain and reuse
	+++: the stream when practical.
	coerce: % -> BinaryWriter;
	+++: Append-mode flag for open.
	fileAppend: Z;
	+++: Binary-mode flag for open.
	fileBinary: Z;
	+++: Read-mode flag for open.
	fileRead: Z;
	+++: Text-mode flag for open.
	fileText: Z;
	+++: Write-mode flag for open.
	fileWrite: Z;
	+++: Opens the named file with the requested mode. Combine fileAppend, fileRead and
	+++: fileWrite with one of fileBinary or fileText, using addition or bitwise
	+++: disjunction. The default is fileRead + fileText. Failure raises FileException.
	open: (String, n:Z == fileRead) -> %;
	+++: Returns the file-position indicator, as ftell does in C.
	position: % -> Z;
	+++: Removes the named file from the file system.
	remove: String -> ();
	+++: Sets the file position to signed offset $n$ from the beginning. Returns $0$
	+++: on success and the C errno value on error.
	setPosition!: (%, Z) -> Z;
	+++: Sets the file position to signed offset $n$ from the end. Returns $0$ on
	+++: success and the C errno value on error.
	setPositionFromEnd!: (%, Z) -> Z;
	+++: Adds signed offset $n$ to the current file position. Returns $0$ on success
	+++: and the C errno value on error.
	setRelativePosition!: (%, Z) -> Z;
	+++: Returns a unique file name with the given prefix.
	uniqueName: String -> String;
} == add {
	Rep == Pointer;

	import {
		fiFflush: Pointer -> ();
		fiFclose: Pointer -> Z;
		fiFgetc: Pointer -> Z;
		fiFtell: Pointer -> Z;
		cerrno: () -> Z;
		fseekset: (Pointer, Z) -> Z;
		fseekcur: (Pointer, Z) -> Z;
		fseekend: (Pointer, Z) -> Z;
		-- TEMPO: NEEDS A TYPE FOR C-int
		-- fputc: (CInteger, Pointer) -> CInteger;
		-- ungetc: (CInteger, Pointer) -> CInteger;
		lfputc: (Z, Pointer) -> Z;
		lungetc: (Z, Pointer) -> Z;
	} from Foreign C;

	-- bit mask for open-mode:
	--	b0    =  0 = noread,   1 = read
	--	b1    =  0 = nowrite,  1 = write
	--	b2    =  0 = noappend, 1 = append
	--	b3    =  0 = text,     1 = binary
	fileAppend:Z		== 4;
	fileBinary:Z		== 8;
	fileRead:Z		== 1;
	fileText:Z		== 0;
	fileWrite:Z		== 2;
	close!(file:%):Z	== { zero? fiFclose rep file => 0; cerrno(); }
	local ok?(file:%):Boolean	== { import from Rep; ~nil?(rep file) }
	position(file:%):Z			== fiFtell rep file;
	local putb!(s:Pointer)(b:Byte):()	== lfputc(b::Z, s);
	local putc!(s:Pointer)(c:Ch):()		== lfputc(ord c, s);
	local getb(s:Pointer)():Byte		== lowByte fiFgetc s;
	local getc(s:Pointer)():Ch		== char fiFgetc s;
	local push(s:Pointer)(c:Ch):()		== lungetc(ord c, s);
	local flush(s:Pointer)():()		== fiFflush s;

	setPosition!(file:%, offset:Z):Z == {
		zero? fseekset(rep file, offset) => 0;
		cerrno();
	}

	setPositionFromEnd!(file:%, offset:Z):Z == {
		zero? fseekend(rep file, offset) => 0;
		cerrno();
	}

	setRelativePosition!(file:%, offset:Z):Z == {
		zero? fseekcur(rep file, offset) => 0;
		cerrno();
	}

	uniqueName(s:String):String == {
		-- YC --> MB: mktemp obsolete in GCC, use mkstemp instead
		-- import { mktemp: Pointer -> Pointer } from Foreign C;
		-- string mktemp pointer(s + "XXXXXX");
		-- Do not import libc mkstemp directly: Aldor's high-level Pointer and
		-- MachineInteger map to FOAM words in generated C, whose prototype
		-- conflicts with the system int mkstemp(char *) declaration on macOS.
		-- salMkstemp is the ABI adapter supplied by sal_util.c.
		import { salMkstemp: Pointer -> MachineInteger } from Foreign C;
		t := s + "XXXXXX";
		salMkstemp pointer t;
		t;
	}

	remove(s:String):() == {
		import { salUnlink: Pointer -> MachineInteger } from Foreign C;
		salUnlink pointer s;
	}

	coerce(file:%):BinaryWriter == {
		assert(ok? file);
		binaryWriter(putb! rep file, flush rep file);
	}

	coerce(file:%):BinaryReader == {
		assert(ok? file);
		binaryReader getb rep file;
	}

	coerce(file:%):TextWriter == {
		assert(ok? file);
		textWriter(putc! rep file, flush rep file);
	}

	coerce(file:%):TextReader == {
		assert(ok? file);
		textReader(getc rep file, push rep file);
	}

	open(name:String, mode:Z):% == {
		import from Rep;
		import { fiFopen:(Pointer,Pointer) -> Pointer; } from Foreign;
		read? := bit?(mode, 0);
		write? := bit?(mode, 1);
		s:String := {
			bit?(mode, 2) => "a";
			read? => "r";
			write? => "w";
			empty;
		}
		if read? and write? then s := s + "+";
		if bit?(mode, 3) then s := s + "b";
		empty? s or nil?(ptr := fiFopen(pointer name, pointer s)) =>
							throw FileException;
		per ptr;
	}
}

+++: FileException is an exception type thrown by file operations.
+++:
+++: ~~~aldor
+++: throw FileException
+++: try ... catch E in { E has FileExceptionType => ... }
+++: ~~~
FileException: FileExceptionType == add;

+++: Exceptions raised by file operations.
define FileExceptionType:Category == with;
