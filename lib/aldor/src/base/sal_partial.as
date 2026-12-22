---------------------------- sal_partial.as ---------------------------------
--
-- This file defines a partial T, i.e. a union of T and failed.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	Z  == MachineInteger;
}


-- Historical documentation: Partial: Manuel Bronstein; 7/10/98; created.
+++: The union of values of $T$ with a distinguished failed value.
Partial(T:Type): with {
	if T has PrimitiveType then PrimitiveType;
	if T has InputType then InputType;
	if T has OutputType then OutputType;
	if T has SerializableType then SerializableType;
	+++: Wraps an element of $T$ as a successful partial value.
	bracket: T -> %;
	+++: The distinguished failed value.
	failed: %;
	+++: Tests whether the partial value is failed.
	failed?: % -> Boolean;
	+++: Extracts the value of $T$. The argument must not be failed.
	retract: % -> T;
} == add {
	Rep == Record(val:T);
	import from Rep;

	failed:%		== per nil;
	failed?(x:%):Boolean	== nil? rep x;
	[x:T]:%			== per [x];
	local leftBracket:Ch	== { import from Z; char 91; }
	local rightBracket:Ch	== { import from Z; char 93; }

	retract(x:%):T 	== {
		import from Boolean;
		assert(~failed? x);
		rep(x).val;
	}

	if T has PrimitiveType then {
		(x:%) = (y:%):Boolean == {
			import from T;
			fy? := failed? y;
			failed? x => fy?;
			~fy? and retract x = retract y;
		}
	}

	if T has HashType then {
		hash(x:%):MachineInteger == {
			import from T;
			failed? x => 0;
			hash retract x;
		}
	}

	if T has OutputType then {
		(p:TextWriter) << (x:%):TextWriter == {
			import from Boolean, Character, T;
			f? := failed? x;
			p << leftBracket << f?;
			if ~f? then p := p << space << retract x;
			p << rightBracket;
		}
	}

	if T has SerializableType then {
		(p:BinaryWriter) << (x:%):BinaryWriter == {
			import from Boolean, T;
			f? := failed? x;
			p := p << f?;
			f? => p;
			p << retract x;
		}

		<< (p:BinaryReader):% == {
			local x:T;
			f?:Boolean := << p;
			if ~f? then x := << p;
			f? => failed;
			[x];
		}
	}

	if T has InputType then {
		<< (p:TextReader):% == {
			import from Boolean, Character, T;
			local c:Character;
			local x:T;
			while space?(c := << p) or c = newline repeat {};
			c ~= leftBracket => throw SyntaxException;
			f?:Boolean := << p;
			if ~f? then x := << p;
			while space?(c := << p) or c = newline repeat {};
			c ~= rightBracket => throw SyntaxException;
			f? => failed;
			[x];
		}
	}
}

extend Generator(T:Type): with { partialNext!: % -> Partial T } == add {
	partialNext!(g:%):Partial T == {
		for x in (g pretend Generator T) repeat return [x];
		failed;
	}
}

