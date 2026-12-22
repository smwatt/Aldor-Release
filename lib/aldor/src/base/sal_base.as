------------------------------ sal_base.as -----------------------------------
--
-- This file defines basic types, whose export are limited to wrapping
-- the built-in FOAM operations. Clients of those types should not have to
-- use the Machine type. Those types should be extended later.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

-- Boolean is not defined yet in the build sequence, so don't import it
#assert DoNotImportBoolean

#include "aldor"

import from Machine;


-- Historical documentation: PackableType: Manuel Bronstein; 14/6/2001; adapted from
-- DenseStorageCategory (axllib).
-- Historical documentation: PrimitiveType: Manuel Bronstein; 28/9/98; created.
+++: Types providing primitive packed arrays of their own elements.
+++: PackedPrimitiveArray(T) can replace PrimitiveArray(T) when $T$ supplies these
+++: operations.
define PackableType: Category == with {
	+++: Returns the element at index $n$ of the primitive array at pointer $a$.
	+++: Indexing starts at $0$.
	getPackedArray: (Pointer, MachineInteger) -> %;
	+++: Stores $x$ at index $n$ of the primitive array at pointer $a$. Indexing
	+++: starts at $0$.
	setPackedArray!: (Pointer, MachineInteger, %) -> ();
	+++: Allocates primitive array storage for $n$ elements.
	newPackedArray: MachineInteger -> Pointer;
}


+++: Basic types supporting equality and inequality tests.
define PrimitiveType: Category == with {
	+++: A true result guarantees that $a$ and $b$ represent the same element. A false
	+++: result need not prove mathematical inequality when full equality is unavailable,
	+++: but guarantees that they do not share the same memory location.
	=: (%, %) -> Boolean;
	+++: Returns the Boolean negation of the equality test $a=b$.
	~=: (%, %) -> Boolean;
	default { (a:%) ~= (b:%):Boolean == ~(a = b); }
}

+++ Union(T) is the disjoint union type former.
+++ Union values are not mutable.
+++
+++ Author: Aldor.org
+++
+++ Overview: Basic
-- The 'export from Boolean' is needed so that 'u case foo' compiles ok
Union(T: Tuple Type): with { export from Boolean } == add;

+++ The Boolean data type supports logical operations.
+++ Both arguments of the binary operations are always evaluated.
+++ The Boolean type is "magic" for the compiler which expects 
+++ Boolean values for such things as if statements.
Boolean: PrimitiveType with {
	~: % -> %;
	coerce: Bool -> %;
	coerce: % -> Bool;
	false:%;
	true:%;
} == add {
	Rep == Bool;

	coerce(b:%):Bool	== rep b;
	coerce(b:Bool):%	== per b;
	false:%			== false@Bool :: %;
	true:%			== true@Bool :: %;
	~(x:%):%		== (~(x::Bool))::%;
	(a:%) = (b:%):%		== (rep a = rep b)::%;

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	(a:%) ~= (b:%):%	== (rep a ~= rep b)::%;
}

+++ MachineInteger implements machine full-word integers.
MachineInteger: PrimitiveType with {
	0:		%;
	1:		%;
	-:		(%, %) -> %;
	bytes:		%;
	coerce:		SInt -> %;
	coerce:		% -> SInt;
        integer:	Literal -> %;
	min:		%;
	max:		%;
	odd?:		% -> Boolean;
	zero?:		% -> Boolean;
} == add {
	Rep == SInt;

	0:%			== per 0;
	1:%			== per 1;
	coerce(n:%):SInt	== rep n;
	coerce(n:SInt):%	== per n;
	min:%			== per min;
	max:%			== per max;
	integer(l: Literal):%	== per convert(l pretend Arr);
	odd?(n:%):Boolean	== odd?(rep n)::Boolean;
	zero?(n:%):Boolean	== zero?(rep n)::Boolean;
	(a:%) = (b:%):Boolean	== (rep a = rep b)::Boolean;
	(a:%) - (b:%):%		== per(rep a - rep b);

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	(a:%) ~= (b:%):Boolean	== (rep a ~= rep b)::Boolean;

	bytes:% == {
		import from Boolean;
		m:SInt := max;
		a:% := 2147483647;
		assert((rep a <= m)::Boolean);
		m::% = a => 4;
		8;
	}
}

+++ AldorInteger implements software integers.
AldorInteger: PrimitiveType with {
	coerce:		BInt -> %;
	coerce:		% -> BInt;
} == add {
	Rep == BInt;

	(a:%) = (b:%):Boolean	== (rep a = rep b)::Boolean;
	coerce(n:%):BInt	== rep n;
	coerce(n:BInt):%	== per n;

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	(a:%) ~= (b:%):Boolean	== (rep a ~= rep b)::Boolean;
}

+++ Characters for natural language text.
+++ In the portable byte code files, characters are represented in ASCII.
+++ In a running program, characters are represented according to the
+++ machine's native character set, e.g. ASCII or EBCDIC.
Character: PrimitiveType with {
	<:	(%, %) -> Boolean;
	<=:	(%, %) -> Boolean;
	char:	MachineInteger -> %;
	coerce:	% -> Char;
	coerce: Char -> %;
	digit?:	% -> Boolean;
	eof:	%;
	letter?:% -> Boolean;
	lower:	% -> %;
	newline:%;
	null:	%;
	ord:	% -> MachineInteger;
	space:	%;
	space?:	% -> Boolean;
	tab:	%;
	upper:	% -> %;
} == add {
	macro Z == MachineInteger;
	import from Z;
	Rep == Char;

	coerce(c:%):Char	== rep c;
	coerce(c:Char):%	== per c;
	ord(c:%):Z		== ord(rep c)::Z;
	char(i:Z):%		== per char(i::SInt);
	newline:%		== per newline;
	space:%			== per space;
	-- TEMPORARY: REALLY NEEDS C-int
	-- eof:%			== char EOF;
	eof:%			== per char(-1@SInt);
	null:%			== char 0;
	tab:%			== char 9;
	digit?(c:%):Boolean	== digit?(rep c)::Boolean;
	letter?(c:%):Boolean	== letter?(rep c)::Boolean;
	space?(c:%):Boolean	== c = space or c = tab;
	lower(c:%):%		== per lower rep c;
	upper(c:%):%		== per upper rep c;
	(a:%) = (b:%):Boolean	== (rep a = rep b)::Boolean;
	(a:%) < (b:%):Boolean	== (rep a < rep b)::Boolean;
	(a:%) <= (b:%):Boolean	== (rep a <= rep b)::Boolean;

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	-- TEMPORARY: TERRIBLE 1.0.2 OPTIMIZER BUG: THIS DEF GETS TAKEN WRONGLY
	-- (a:%) ~= (b:%):Boolean	== (rep a ~= rep b)::Boolean;
}

+++ Bytes, mostly for I/O to binary streams
Byte: PrimitiveType with {
	coerce: % -> XByte;
	coerce: XByte -> %;
	coerce: % -> MachineInteger;
	coerce: Character -> %;
	coerce: % -> Character;
	eof:	%;
	lowByte: MachineInteger -> %;
} == add {
	macro Z == MachineInteger;
	Rep == XByte;

	coerce(b:%):XByte	== rep b;
	coerce(b:XByte):%	== per b;
	coerce(c:Character):%	== lowByte ord c;
	coerce(n:%):Character	== char(n::Z);
	lowByte(n:Z):%		== per convert(n::SInt);
	(a:%) = (b:%):Boolean	== { import from Z; (a::Z) = (b::Z); }
	eof:%			== (eof$Character) :: %;
	coerce(n:%):Z		== convert(rep n)@SInt :: Z;

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	(a:%) ~= (b:%):Boolean	== { import from Z; (a::Z) ~= (b::Z); }
}

+++ Pointer is the type of pointers to opaque objects.
Pointer:  PrimitiveType with {
	coerce:	 % -> MachineInteger;
	coerce:	 MachineInteger -> %;
        nil:     %;
        nil?:    % -> Boolean;
} == add {
	macro Z == MachineInteger;
        Rep == Ptr;
	coerce(p:%):Z		== convert(rep p)@SInt ::MachineInteger;
	coerce(n:Z):%		== per convert(n::SInt);
        nil:%			== per nil;
        nil?(p:%):Boolean	== nil?(rep p)::Boolean;
	(a:%) = (b:%):Boolean	== (rep a = rep b)::Boolean;

	-- THOSE ARE BETTER THAN THE CORRESPONDING CATEGORY DEFAULTS
	(a:%) ~= (b:%):Boolean	== (rep a ~= rep b)::Boolean;
}

extend Tuple(T: Type): with {
	element: (%, MachineInteger) -> T;
	dispose!: % -> ();
	length: % -> MachineInteger;
	tuple: (MachineInteger, Pointer) -> %;
} == add {
	macro Z == MachineInteger;
	Rep == Record(size: SInt, values: Arr);

	import from Rep, Machine, Z;

	tuple(n:Z, v:Pointer):%	== per [n::SInt, v pretend Arr];
	length(t:%):Z		== rep(t).size::Z;
	element(t:%, i:Z):T	== get(T)(rep(t).values, prev(i::SInt));

	dispose!(t:%):() == {
		dispose! rep(t).values;
		dispose! rep(t);
	}
}

+++ Record(T) is the n-ary record type former.
extend Record(T: Tuple Type): with {
	nil: %;
	nil?: % -> Boolean;
} == add {
	nil:%			== nil$Pointer pretend %;
	nil?(r:%):Boolean	== nil?(r pretend Pointer)$Pointer;
}

