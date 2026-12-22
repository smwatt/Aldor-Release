---------------------------- sal_gener.as ----------------------------------
--
-- This file defines exception-throwing generators.
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

-- Boolean is not defined yet in the build sequence, so don't import it
#assert DoNotImportBoolean

#include "aldor"


-- Historical documentation: Generator: Manuel Bronstein; 13/12/99; created.
-- Historical documentation: Generator: Manuel Bronstein; 30/1/2003; added interlacing (in
-- an extension).
-- Historical documentation: Generator: Manuel Bronstein; 7/4/2003; added concat (in an
-- extension).
-- Historical documentation: Generator: Manuel Bronstein; 26/6/2003; added partialNext! (in
-- an extension).
-- Historical documentation: GeneratorException: Manuel Bronstein; 13/12/99; created.
-- Historical documentation: GeneratorExceptionType: Manuel Bronstein; 13/12/99; created.
+++: Values of $T$ obtained serially by repeat or collect forms.
+++: Concatenating generators $g_i$ that produce $t_{i1},t_{i2},…$ yields
+++:
+++: $$t_{11},t_{12},…,t_{21},t_{22},…,t_{n1},t_{n2},…$$
+++:
+++: and stops after the last generator stops.
+++: Interlacing generators $g_i$ that produce $t_{i1},t_{i2},…$ yields
+++:
+++: $$t_{11},t_{21},…,t_{n1},t_{12},t_{22},…,t_{n2},…$$
+++:
+++: and stops as soon as any input generator stops.
Generator(T:Type): with {
-- partialNext! is implemented in an extend in sal_partial.as
-- while concat and interlacing are implemented in an extend in sal_list.as
	+++: Produces the next element and advances the generator. An empty generator raises
	+++: GeneratorException. The partialNext! extension instead returns failed when the
	+++: generator is empty.
	next!: % -> T;
} == add {
	next!(g:%):T == {
		for x in (g pretend Generator T) repeat return x;
		throw GeneratorException;
	}
}

+++: GeneratorException is an exception type thrown by stepping through an empty generator.
+++:
+++: ~~~aldor
+++: throw GeneratorException
+++: try ... catch E in { E has GeneratorExceptionType => ... }
+++: ~~~
GeneratorException: GeneratorExceptionType == add;

+++: Exceptions raised by generators.
define GeneratorExceptionType:Category == with;

