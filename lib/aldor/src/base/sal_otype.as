----------------------------- sal_otype.as ----------------------------------
--
-- This file defines writable objects
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel libaldor (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

-- Historical documentation: Manuel Bronstein, 28/9/98, created;
-- 14/11/2003, added the unary form of <<.
+++: Types whose objects can be written to a \aldor{TextWriter}.
+++: These equivalent examples write "65 " to standard output.
+++: ~~~aldor
+++: import from TextWriter, MachineInteger, Character;
+++: stdout << 65 << space;
+++: ~~~
+++: ~~~aldor
+++: import from TextWriter, MachineInteger, Character;
+++: f := << 65;
+++: f(stdout) << space;
+++: ~~~

define OutputType: Category == with {
	<<: (TextWriter, %) -> TextWriter;
	++: Writes the value in text format and returns the writer after the write.
	++: Its curried form is \aldor{<< @ (% -> TextWriter -> TextWriter)}.
	<<: % -> TextWriter -> TextWriter;
	++: For an argument $x$, returns the function $s ↦ s << x$.
	++: See \aldor{<< @ ((TextWriter, %) -> TextWriter)} for direct output.
	default {
		(<<)(a:%)(port:TextWriter):TextWriter == port << a;
	}
}

