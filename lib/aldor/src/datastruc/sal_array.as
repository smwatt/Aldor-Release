---------------------------- sal_array.as ----------------------------------
--
-- This file defines arrays with base-translations.
-- Those arrays are 0-indexed and do not carry out bound-checking.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli ©INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	A  == PrimitiveArray;
	Z  == MachineInteger;
	Ch == Character;
}


-- Historical documentation: Array: Manuel Bronstein; 7/10/98; created.
-- Historical documentation: Array: Manuel Bronstein; 21/10/99; added exceptions.
-- Historical documentation: ArrayException: Manuel Bronstein; 21/10/99; created.
-- Historical documentation: ArrayExceptionType: Manuel Bronstein; 21/10/99; created.
-- Historical documentation: ArrayType: Manuel Bronstein; 12/04/2000; created.
+++: Arrays of $T$, $0$-indexed and without bounds checking.
Array(T:Type): ArrayType(T, A T) == add {
	Rep == Record(size:Z, arr: A T);
	import from A T;

	#(x:%):Z			== { import from Rep; rep(x).size }
	data(x:%):A T			== { import from Rep; rep(x).arr }
	array(p:A T, n:Z):%		== { import from Rep; per [n, p] }
	firstIndex:Z			== 0;
	empty:%				== { import from Z; array(empty, 0) }

	apply(x:%, n:Z):T == {
		assert(n >= 0 and n < #x);
		data(x).n;
	}
	set!(x:%, n:Z, y:T):T == {
		assert(n >= 0 and n < #x);
		data(x).n := y;
	}

	resize!(x:%, n:Z):% == {
		assert(n >= 0);
		a := data x;
		if n > #x then a := resize!(a, #x, n);
		reset!(x, n, a);
	}

	local reset!(x:%, n:Z, a:A T):% == {
		import from Rep;
		rep(x).size := n;
		rep(x).arr := a;
		x;
	}

	copy!(b:%, a:%):% == {
		import from Z;
		q:A T := {
			(n := #a) > #b => new n;
			data b;
		}
		p := data a;		-- optimizes code generation
		for i in 0..prev n repeat q.i := p.i;
		reset!(b, n, q);
	}
}

+++: ArrayException is an exception type thrown by array access.
+++:
+++: ~~~aldor
+++: throw ArrayException
+++: try ... catch E in { E has ArrayExceptionType => ... }
+++: ~~~
ArrayException: ArrayExceptionType == add;

+++: Exceptions raised by array access.
define ArrayExceptionType:Category == with;


+++: Arrays of $T$ represented by underlying primitive data of type ${PT}$.
define ArrayType(T:Type, PT:PrimitiveArrayType T):
	Category == BoundedFiniteLinearStructureType T with {
	+++: Views the first $n$ entries of the primitive array $p$ without copying them.
	array: (PT, Z) -> %;
	if T has TotallyOrderedType then {
		TotallyOrderedType;
		+++: Searches an array sorted in increasing order for $t$. Returns (found?, i), with
		+++: $0≤ i<\#a$ and $t=a.i$ when found? is true. Otherwise:
		+++: - if $i<0$, then $t<a.0$;
		+++: - if $i≥\#a-1$, then $t>a(\#a-1)$;
		+++: - if $0≤ i<\#a-1$, then $a.i<t<a(i+1)$.
		+++: Use BinarySearch directly when a different ordering is required.
		binarySearch: (T, %) -> (Boolean, Z);
	}
	+++: Returns the underlying primitive data without copying, for efficient repeated
	+++: element access or passing data to C functions.
	data: % -> PT;
	+++: Creates $n$ uninitialized entries, where $n$ must be nonnegative.
	new: Z -> %;
	+++: Resizes the array to nonnegative length $n$, retaining the existing prefix of
	+++: length $\min(n,\#a)$. Newly added entries are uninitialized.
	resize!: (%, Z) -> %;
	+++: Sorts $a$ in place using $x<y\iff f(x,y)$.
	sort!: (%, (T, T) -> Boolean) -> %;
	if T has TotallyOrderedType then {
		+++: Sorts $a$ in place using the ordering of $T$.
		sort!: % -> %;
	}
	default {
		import from PT;

		local comma:Ch			== { import from Z; char 44; }
		local leftBracket:Ch		== { import from Z; char 91; }
		local rightBracket:Ch		== { import from Z; char 93; }
		empty?(a:%):Boolean		== { import from Z; zero? #a; }
		free!(x:%):()			== free! data x;
		new(n:Z):%			== array(new n, n);
		new(n:Z, x:T):%			== array(new(n, x), n);
		bracket(t:Tuple T):%		== array(bracket t, length t);

		sort!(a:%, f:(T, T) -> Boolean):% == {
			import from Z;
			zero?(n := #a) => empty;
			sort!(data a, 0, prev n, f);
			a;
		}

		map!(f:T -> T)(a:%):% == {
			import from Z;
			zero?(n := #a) => empty;
			p := data a;		-- optimizes code generation
			for i in 0..prev n repeat p.i := f(p.i);
			a;
		}

		map(f:T -> T)(a:%):% == {
			import from Z;
			zero?(n := #a) => empty;
			b:% := new n;
			p := data a;		-- optimizes code generation
			q := data b;		-- optimizes code generation
			for i in 0..prev n repeat q.i := f(p.i);
			b;
		}

		copy(a:%):% == {
			import from Z;
			zero?(n := #a) => empty;
			b:% := new n;
			p := data a;		-- optimizes code generation
			q := data b;		-- optimizes code generation
			for i in 0..prev n repeat q.i := p.i;
			b;
		}

		generator(a:%):Generator T == generate {
			import from Z;
			p := data a;		-- optimizes code generation
			for i in 0..prev(#a) repeat yield(p.i);
		}

		bracket(g:Generator T):% == {
			import from Z, List T;
			l:List T := [g];
			a:% := new(n := #l);
			p := data a;		-- optimizes code generation
			for t in l for i in 0.. repeat p.i := t;
			a;
		}

		if T has PrimitiveType then {
			linearSearch(t:T, a:%, start:Z):(Boolean, Z, T) == {
				assert(start >= firstIndex);
				p := data a;	-- optimizes code generation
				for n in start-firstIndex..prev(#a) repeat {
					p.n=t => return(true,n+firstIndex,p.n);
				}
				(false, prev firstIndex, t);
			}

			(a:%) = (b:%):Boolean == {
				import from Z, T;
				(n := #a) ~= #b => false;
				p := data a;	-- optimizes code generation
				q := data b;	-- optimizes code generation
				for i in 0..prev n repeat {
					p.i ~= q.i => return false;
				}
				true;
			}
		}

		apply(x:%, n:Z):T == {
			assert(n >= 0 and n < #x);
			data(x).n;
		}

		set!(x:%, n:Z, y:T):T == {
			assert(n >= 0 and n < #x);
			data(x).n := y;
		}

		if T has OutputType then {
			(p:TextWriter) << (a:%):TextWriter == {
				import from Ch, Boolean, Z, T;
				n := #a;
				x := data a;	-- optimizes code generation
				p := p << leftBracket;
				if ~zero?(n) then p := p << x.0;
				for i in 1..prev n repeat p:= p << comma << x.i;
				p << rightBracket;
			}
		}

		if T has InputType then {
			<< (p:TextReader):% == {
				import from Z, List T;
				l:List T := << p;
				empty? l => empty;
				a:% := new(#l, first l);
				for x in l for n in 0.. repeat a.n := x;
				free! l;
				a;
			}
		}

		if T has SerializableType then {
			<< (p:BinaryReader):% == {
				import from Z, T;
				n:Z := << p;		-- read size first
				zero? n => empty;
				array(read(p, n), n);
			}
		}

		if T has TotallyOrderedType then {
			sort!(a:%):% == sort!(a, <$T);

			binarySearch(t:T, a:%):(Boolean, Z) == {
				import from BinarySearch(Z, _
						T pretend TotallyOrderedType);
				p := data a;	-- optimizes code generation
				binarySearch(t, (i:Z):T +-> p.i, 0, prev(#a));
			}

			(a:%) < (b:%):Boolean ==  {
				import from Z, T;
				for x in a for y in b repeat {
					x ~= y => return(x < y);
				}
				#a < #b;
			}
		}
	}
}
