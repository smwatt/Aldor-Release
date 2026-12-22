---------------------------- sal_table.as ------------------------------------
--
-- This file defines a common category for various sort of tables
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1999, Version 29-10-98
-- Logiciel Salli (c) INRIA 1999, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Z  == MachineInteger;
	Ch == Character;
}

-- Historical documentation: TableException: Manuel Bronstein; 24/06/2003; created.
-- Historical documentation: TableExceptionType: Manuel Bronstein; 24/06/2003; created.
-- Historical documentation: TableType: Manuel Bronstein; 16/10/98; created.
+++: TableException is an exception type thrown by table access.
+++:
+++: ~~~aldor
+++: throw TableException
+++: try ... catch E in { E has TableExceptionType => ... }
+++: ~~~
TableException: TableExceptionType == add;

+++: Exceptions raised by table access.
define TableExceptionType:Category == with;


+++: Discrete many-to-one mappings from unique keys in $K$ to entries in $V$. Each
+++: table slot is identified by one key.
define TableType(K:PrimitiveType, V:Type): Category ==
	BoundedFiniteDataStructureType Cross(K, V) with {
	if K has InputType and V has InputType then InputType;
	if K has OutputType and V has OutputType then OutputType;
	if K has SerializableType and V has SerializableType then
							SerializableType;
	+++: Creates the table $[k_1=v_1,\dots,k_n=v_n]$.
	bracket: Tuple Cross(K, V) -> %;
	+++: Returns the entry for key $k$, which must be present. An absent key causes an
	+++: error; use \aldor{find} when membership is unknown.
	apply: (%, K) -> V;
	+++: Yields every entry in the table.
	entries: % -> Generator V;
	+++: Yields every key in the table.
	keys: % -> Generator K;
	+++: Returns the entry with key $k$ when present, or failed otherwise.
	find: (K, %) -> Partial V;
	+++: Returns the number of actual entries, which may differ from the table's allocated
	+++: size.
	numberOfEntries: % -> Z;
	+++: Sets the entry with key $k$ to $v$ and returns $v$.
	set!: (%, K, V) -> V;
	+++: Creates an empty table. Storage grows as entries are inserted.
	table: () -> %;
	+++: Creates an empty table with initial space for $n$ entries. Storage grows as
	+++: entries are inserted.
	table: Z -> %;
	default {
		local leftBracket:Ch	== { import from String; char "[" }
		local rightBracket:Ch	== { import from String; char "]" }
		local comma:Ch		== { import from String; char "," }

		[tp:Tuple Cross(K, V)]:% == {
			import from Z;
			t := table(n := length tp);
			for i in 1..n repeat {
				(k, v) := element(tp, i);
				t.k := v;
			}
			t;
		}

		apply(t:%, k:K):V == {
			import from Partial V;
			retract find(k, t);
		}

		keys(t:%):Generator K == generate {
			for pair in t repeat {
				(k, e) := pair;
				yield k;
			}
		}

		entries(t:%):Generator V == generate {
			for pair in t repeat {
				(k, e) := pair;
				yield e;
			}
		}

		if K has SerializableType and V has SerializableType then {
			(p:BinaryWriter) << (t:%):BinaryWriter == {
				import from Z, K, V;
				p := p << #t << numberOfEntries t;
				for pair in t repeat {
					(k, e) := pair;
					p := p << k << e;
				}
				p;
			}

			<< (p:BinaryReader):% == {
				import from Z, K, V;
				local k:K;
				t := table(<< p);
				n:Z := << p;
				for i in 1..n repeat { k := << p; t.k := << p }
				t;
			}
		}

		if K has InputType and V has InputType then {
			<< (p:TextReader):% == {
				import from Ch, Z, K, V;
				local c:Ch;
				local k:K;
				while space?(c:= << p) or c = newline repeat {};
				c ~= leftBracket => throw SyntaxException;
				t := table(<< p);
				while space?(c:= << p) or c = newline repeat {};
				while c = comma repeat {
					while space?(c := << p) repeat {};
					c~=leftBracket => throw SyntaxException;
					k := << p;
					while space?(c := << p)
						or c = newline repeat {};
					c ~= comma => throw SyntaxException;
					t.k := << p;
					while space?(c := << p)
						or c = newline repeat {};
					c~=rightBracket=> throw SyntaxException;
					while space?(c := << p)
						or c = newline repeat {};
				}
				c = rightBracket => t;
				push!(c, p);
				throw SyntaxException;
			}
		}

		if K has OutputType and V has OutputType then {
			(p:TextWriter) << (t:%):TextWriter == {
				import from Boolean, Ch, Z, K, V;
				p := p << leftBracket << #t;
				for pair in t repeat {
					(k, e) := pair;
					p := p << comma << leftBracket << k;
					p := p << comma << e << rightBracket;
				}
				p << rightBracket;
			}
		}
	}
}
