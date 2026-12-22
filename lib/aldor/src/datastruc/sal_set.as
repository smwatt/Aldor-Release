---------------------------- sal_set.as ------------------------------------
--
-- This file defines basic sets
--
-- Copyright (c) Manuel Bronstein 1999
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	Z  == MachineInteger;
}


-- Historical documentation: Set: Manuel Bronstein; 9/11/99; created.
+++: Sets of $T$, $1$-indexed and without bounds checking.
Set(T:PrimitiveType): Join(BoundedFiniteLinearStructureType T,
					DynamicDataStructureType T) with {
	+++: Returns the difference $x-y=\{a∈ x\st a∉ y\}$.
	-: (%, %) -> %;
	+++: Returns $x\cap y=\{a\st a∈ x\mbox{ and }a∈ y\}$.
	intersection: (%, %) -> %;
	+++: Returns $x\cap y=\{a\st a∈ x\mbox{ and }a∈ y\}$, modifying $x$ in place.
	+++: No copy of $x$ is made. Retain the result before using the old variable again,
	+++: as in `x := intersection!(x, y)`.
	intersection!: (%, %) -> %;
	+++: Returns $x-y=\{a∈ x\st a∉ y\}$, modifying $x$ in place. No copy of
	+++: $x$ is made. Retain the result before using the old variable again,
	+++: as in `x := minus!(x, y)`.
	minus!: (%, %) -> %;
	+++: Returns $x\cup\{t\}$.
	union: (%, T) -> %;
	+++: Returns the union $x\cup y=\{a\st a∈ x\mbox{ or }a∈ y\}$.
	union: (%, %) -> %;
	+++: Returns $x\cup\{t\}$, modifying $x$ in place. No copy of $x$ is made.
	+++: Retain the result before using the old variable again.
	union!: (%, T) -> %;
	+++: Returns the union $x\cup y=\{a\st a∈ x\mbox{ or }a∈ y\}$, modifying $x$
	+++: in place. No copy of $x$ is made. Retain the result before using the old
	+++: variable again,
	+++: as in `x := union!(x, y)`.
	union!: (%, %) -> %;
} == add {
	Rep == List T;
	import from Rep;

	empty:%				== per empty;
	empty?(l:%):Boolean		== empty? rep l;
	apply(l:%, n:Z):T		== rep(l).n;
	firstIndex:Z			== firstIndex$Rep;
	copy(l:%):%			== per copy rep l;
	#(l:%):Z			== #(rep l);
	generator(l:%):Generator T	== generator rep l;
	free!(l:%):()			== free! rep l;
	(l:%) + (n:Z):%			== per(rep(l) + n);
	union(l:%, x:T):%		== union!(copy l, x);
	union(l1:%, l2:%):%		== union!(copy l1, l2);
	intersection(l1:%, l2:%):%	== intersection!(copy l1, l2);
	(l1:%) - (l2:%):%		== minus!(copy l1, l2);
	map(f:T -> T)(l:%):%		== map!(f)(copy l);
	copy!(m:%, l:%):%		== per copy!(rep m, rep l);
	member?(t:T, l:%):Boolean	== member?(t, rep l);
	insert!(t:T, l:%):%		== insert(t, l);
	remove(t:T, l:%):%		== per remove(t, rep l);
	remove!(t:T, l:%):%		== per remove!(t, rep l);
	removeAll(t:T, l:%):%		== remove(t, l);
	removeAll!(t:T, l:%):%		== remove!(t, l);
	local comma:Ch			== char 44;
	local leftBracket:Ch		== char 123;
	local rightBracket:Ch		== char 125;
	linearSearch(t:T, s:%, n:Z):(Boolean, Z, T) == linearSearch(t,rep s,n);

	insert(t:T, l:%):% == {
		member?(t, l) => l;
		per cons(t, rep l);
	}

	map!(f:T -> T)(l:%):% == {
		empty? l  => empty;
		ll := rep l;
		ll.1 := f first ll;
		lr := map!(f)(per rest ll);
		member?(first ll, lr) => lr;
		setRest!(ll, rep lr);
		per ll;
	}

	minus!(l1:%, l2:%):% == {
		empty? l1 or empty? l2 => l1;
		x := first(l := rep l1);
		ll := per rest l;
		member?(x, l2) => minus!(ll, l2);
		setRest!(l, rep minus!(ll, l2));
		per l;
	}

	intersection!(l1:%, l2:%):% == {
		empty? l1 or empty? l2 => empty;
		x := first(l := rep l1);
		ll := per rest l;
		member?(x, l2) => per setRest!(l, rep intersection!(ll, l2));
		intersection!(ll, l2);
	}

	union!(l:%, x:T):% == {
		member?(x, l) => l;
		per cons(x, rep l);
	}

	union!(l1:%, l2:%):% == {
		for x in l2 repeat l1 := union!(l1, x);
		l1;
	}

	new(n:Z, t:T):% == {
		assert(n >= 0);
		zero? n => empty;
		[t];
	}

	set!(l:%, n:Z, x:T):T == {
		assert(1 <= n);
		(ll, m) := find(x, rep l);
		rep(l).n := x;
		empty? ll or n = m => x;	-- no other occurence of x in l
		delete!(rep l, max(n, m));
		x;
	}

	bracket(t:Tuple T):% == {
		import from Z;
		l:% := empty;
		for n in length(t)..1 by -1 repeat l := union!(l, element(t,n));
		l;
	}

	bracket(g:Generator T):% == {
		l:% := empty;
		for t in g repeat l := union!(l, t);
		l;
	}

	(l1:%) = (l2:%):Boolean == {
		import from Z;
		#l1 ~= #l2 => false;
		for a in l1 repeat ~member?(a, l2) => return false;
		true;
	}

	if T has OutputType then {
		(p:TextWriter) << (l:%):TextWriter == {
			import from Character, Boolean, T;
			p := p << leftBracket;
			if ~empty?(ll := rep l) then {
				p := p << first ll;
				while ~empty?(ll := rest ll) repeat
					p := p << comma << first ll;
			}
			p << rightBracket;
		}
	}

	if T has SerializableType then {
		<< (p:BinaryReader):% == {
			import from Z, T;
			l:% := empty;
			n:Z := << p;			-- read size first
			for i in 1..n repeat l := union!(l, (<< p)@T);
			l;
		}
	}

	if T has InputType then {
		<< (p:TextReader):% == {
			import from Character, Z, T;
			local c:Character;
			while space?(c := << p) or c = newline repeat {};
			l:% := empty;
			c ~= leftBracket => throw SyntaxException;
			c := comma;
			while c = comma repeat {
				l := union!(l, (<< p)@T);
				while space?(c := <<p) or c = newline repeat {};
			}
			c = rightBracket => l;
			push!(c, p);
			throw SyntaxException;
		}
	}
}
