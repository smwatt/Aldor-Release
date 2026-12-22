---------------------------- sal_segment.as ------------------------------------
--
-- Int segments
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	I  == MachineInteger;
}


-- Historical documentation: IntegerSegment: Manuel Bronstein; 26/10/98; created.
+++: Equally spaced integers in a closed range $[a,b]$ or an open range
+++: $[a,+∞)$.
IntegerSegment(Z:IntegerType):
	Join(PrimitiveType, InputType, OutputType, SerializableType) with {
		+++: Creates the open range $[a,+∞)$ with unit step.
		.. : Z -> %;
		+++: Creates the closed range $[a,b]$ with unit step.
		.. : (Z, Z) -> %;
		+++: Changes the segment in place to select every $n$th integer:
		+++: $a,a+n,a+2n,…$ within its range. No new segment is created; its previous
		+++: step is lost.
		by: (%, Z) -> %;
		+++: Returns the step between successive integers of the segment.
		step: % -> Z;
		+++: Iterates over the segment in succession. This example sums positive even machine
		+++: integers smaller than $n$.
		+++:
		+++: ~~~aldor
		+++: evenSum(n:MachineInteger):MachineInteger == {
		+++:     s := 0;
		+++:     for x in 2..prev(n) by 2 repeat s := s + x;
		+++:     s;
		+++: }
		+++: ~~~
		generator: % -> Generator Z;
		+++: Returns the upper bound. The result is undefined for an open segment.
		high: % -> Z;
		+++: Returns the lower bound of the segment.
		low: % -> Z;
		+++: Tests whether the range is infinite.
		open?: % -> Boolean;
} == add {
	Rep == Record(open: Boolean, low:Z, high:Z, step:Z);

	(a:Z).. :%	== { import from Boolean, Rep; per [true, a, a, 1]; }
	(a:Z)..(b:Z):%	== { import from Boolean, Rep; per [false, a, b, 1]; }
	(s:%) by (c:Z):%== { import from Rep; rep(s).step := c; s; }
	low(s:%):Z		== { import from Rep; rep(s).low; }
	high(s:%):Z		== { import from Rep; rep(s).high; }
	step(s:%):Z		== { import from Rep; rep(s).step; }
	open?(s:%):Boolean	== { import from Rep; rep(s).open; }
	local comma:Ch		== { import from I; char 44; }
	local dot:Ch		== { import from I; char 46; }
	local leftBracket:Ch	== { import from I; char 91; }
	local rightBracket:Ch	== { import from I; char 93; }

	(s:%) = (t:%):Boolean == {
		import from Z;
		open? s = open? t and low s = low t
			and high s = high t and step s = step t;
	}

	-- BUG 1182: DOES NOT INLINE WELL IF BROKEN INTO SUBFUNCTIONS
	generator(s:%):Generator Z == generate {
		import from Z;
		op? := open? s;
		a := low s;
		one?(c := step s) => {
			op? => repeat { yield a; a := next a }
			b := high s;
			while a <= b repeat { yield a; a := next a }
		}
		op? => repeat { yield a; a := a + c; }
		b := high s;
		c < 0 => while b <= a repeat { yield a; a := a + c }
		while a <= b repeat { yield a; a := a + c; }
	}

	-- prints as ..[from, to, step, open?]
	(p:TextWriter) << (s:%):TextWriter == {
		import from Z, Boolean, Character;
		p << dot << dot << leftBracket << low s << comma << high s _
		  << comma << step s << comma << open? s << rightBracket;
	}

	<< (p:TextReader):% == {
		import from Z, Boolean, Character, Rep;
		local c:Character;
		while space?(c := << p) or c = newline repeat {}
		(c ~= dot) or (c:=<<p) ~= dot or (c:=<<p) ~= leftBracket => {
			push!(c, p);
			throw SyntaxException;
		}
		lo:Z := << p;
		while space?(c := << p) or c = newline repeat {}
		c ~= comma => {
			push!(c, p);
			throw SyntaxException;
		}
		hi:Z := << p;
		while space?(c := << p) or c = newline repeat {}
		c ~= comma => {
			push!(c, p);
			throw SyntaxException;
		}
		st:Z := << p;
		while space?(c := << p) or c = newline repeat {}
		c ~= comma => {
			push!(c, p);
			throw SyntaxException;
		}
		op?:Boolean := << p;
		while space?(c := << p) or c = newline repeat {}
		c = rightBracket => per [op?, lo, hi, st];
		push!(c, p);
		throw SyntaxException;
	}

	(p:BinaryWriter) << (s:%):BinaryWriter == {
		import from Z, Boolean;
		p << open? s << low s << high s << step s;
	}

	<< (p:BinaryReader):% == {
		import from Boolean, Z, Rep;
		op?:Boolean := << p;
		lo:Z := << p;
		hi:Z := << p;
		st:Z := << p;
		per [op?, lo, hi, st];
	}
}
