---------------------- ald_symtab.as -------------------------------
--
-- Symbol tables (e.g. for read-eval loops)
--
-- Copyright (c) Manuel Bronstein 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995-97
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: SymbolTable: Manuel Bronstein; 10/01/96; created.
+++: Symbol tables with values of type $T$.
SymbolTable(T:PrimitiveType):with {
	+++: Looks up the symbol, returning its value if found and failed otherwise.
	apply: (%, Symbol) -> Partial T;
	+++: Assigns $v$ to symbol $x$ in table $t$, replacing any previous value, and
	+++: returns $v$.
	set!: (%, Symbol, T) -> T;
	+++: Creates an empty symbol table.
	table: () -> %;
} == add {
	Rep == HashTable(Symbol, T);
	import from Rep;

	apply(t:%, key:Symbol):Partial T	== find(key, rep t);
	set!(t:%, key:Symbol, v:T):T		== set!(rep t, key, v);
	table():%				== per table();
}

-- Those are documented in the corresponding types
-- Those hash-tables make those types non-reentrant
macro OPT == SymbolTable MachineInteger;
extend TextWriter: with { options:OPT } == add { options:OPT == table(); }
extend TextReader: with { options:OPT } == add { options:OPT == table(); }
extend BinaryWriter: with { options:OPT } == add { options:OPT == table(); }
extend BinaryReader: with { options:OPT } == add { options:OPT == table(); }

