------------------------------ sal_bool.as ----------------------------------
--
-- This file extends Boolean to its final salli category
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

-- Boolean is extended in this file, so don't import it
#assert DoNotImportBoolean

#include "aldor"


-- Historical documentation: Boolean: Manuel Bronstein; 28/9/98; created.
-- Historical documentation: BooleanArithmeticType: Manuel Bronstein; 28/9/98; created.
+++: The Boolean values true and false.
+++: The constants true and false denote the corresponding Boolean values.
extend Boolean:Join(BooleanArithmeticType, HashType) == add {
	import from Machine;
	Rep == Bool;

	(a:%) /\ (b:%):%		== per(rep a /\ rep b);
	(a:%) \/ (b:%):%		== per(rep a \/ rep b);
	hash(a:%):MachineInteger	== { a => 1; 0 }

	-- TEMPORARY (BUG1182) DEFAULTS DON'T INLINE WELL
	xor(a:%, b:%):% == (a /\ ~b) \/ (~a /\ b);
}


+++: Types supporting logical or bitwise Boolean arithmetic.
define BooleanArithmeticType:Category == PrimitiveType with {
	+++: Returns the logical or bitwise negation of its argument.
	~: % -> %;
	+++: Returns the logical or bitwise conjunction of its arguments. For Boolean values
	+++: both arguments are evaluated, unlike short-circuit and.
	/\: (%, %) -> %;
	+++: Returns the logical or bitwise disjunction of its arguments. For Boolean values
	+++: both arguments are evaluated, unlike short-circuit or.
	\/: (%, %) -> %;
	+++: Returns exclusive or:
	+++:
	+++: $$
	+++: (a \wedge \sim b) \vee (~\sim a \wedge b)\,.
	+++: $$
	+++:
	+++: The operations may be logical or bitwise, according to the type. For machine
	+++: integers $a=5$, $b=7$, negation is $-6$, conjunction is $5$,
	+++: disjunction is $7$, and exclusive or is $2$.
	xor: (%, %) -> %;
	default xor(a:%, b:%):% == (a /\ ~b) \/ (~a /\ b);
}

