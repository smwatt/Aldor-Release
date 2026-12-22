---------------------------- sal_manip.as ---------------------------------
--
-- This file defines output stream manipulators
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


-- Historical documentation: WriterManipulator: Manuel Bronstein; 26/10/98; created.
+++: Manipulators for text and binary writers.
WriterManipulator: OutputType with {
	+++: Applies the manipulator to the binary writer and returns the writer after the
	+++: action.
	<<: (BinaryWriter, %) -> BinaryWriter;
	+++: Sending endnl to a text or binary writer causes a newline
	+++: to be sent to the stream and then the stream to be flushed,
	+++: so `s << endnl` is equivalent to `flush!(s << newline)`.
	endnl: %;
	+++: Sending flush to a text or binary writer causes the stream to
	+++: be flushed, so `s << flush` is equivalent to `flush!(s)`.
	+++: Has no effect on unbuffered streams, such as stderr.
	flush: %;
} == add {
	Rep == Ch;
	import from Rep, Z;

	flush:%			== per char 0;
	endnl:%			== per char 1;
	local int(x:%):Z	== ord rep x;

	(s:BinaryWriter) << (x:%):BinaryWriter == {
		import from Byte;
		zero?(n := int x) => flush! s;
		n = 1 => { write!(newline::Byte, s); flush! s; }
		never;
	}

	(s:TextWriter) << (x:%):TextWriter == {
		zero?(n := int x) => flush! s;
		n = 1 => { write!(newline, s); flush! s; }
		never;
	}
}
