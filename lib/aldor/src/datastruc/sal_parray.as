---------------------------- sal_parray.as ----------------------------------
--
-- This file defines primitive arrays with base-translations.
-- Those arrays are 0-indexed and do not do bound-checking.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: PrimitiveArray: Manuel Bronstein; 28/9/98; created.
-- Historical documentation: PrimitiveArrayType: Manuel Bronstein; 25/5/2000; created.
+++: Primitive arrays of $T$, $0$-indexed and without bounds checking in release
+++: builds. Debug builds check primitive-array bounds.
PrimitiveArray(T:Type): PrimitiveArrayType T == add {
	import from Machine;
#if DEBUG
	Rep == Record(sz:Z, data:Arr);
	local size(x:%):Z	== { import from Rep; { empty? x => 0; rep(x).sz }}
	local arr(x:Arr, n:Z):%	== { import from Rep; { zero? n => empty; per [n,x]}}
	local data(x:%):Arr == {
		import from Rep;
		empty? x => (nil$Pointer) pretend Arr;
		rep(x).data;
	}
#else
	Rep == Arr;
	local data(x:%):Arr	== rep x;
	local arr(x:Arr, n:Z):%	== per x;
	local arr(x:Arr):%	== per x;
#endif

	array(p:Pointer, n:Z):%		== arr(p pretend Arr, n);
	pointer(a:%):Pointer		== data(a) pretend Pointer;
	empty:%				== (nil$Pointer) pretend %;
	empty?(a:%):Boolean		== nil?(a pretend Pointer)$Pointer;
	firstIndex:Z			== 0;

	free!(x:%):() == {
		import from Boolean;
		if ~empty?(x) then dispose! data x;
	}

	resize!(a:%, oldsz:Z, newsz:Z):% == {
		assert(oldsz >= 0); assert(newsz >= 0);
		newsz <= oldsz => a;
		b := new newsz;
		for i in 0..prev oldsz repeat b.i := a.i;
		free! a;
		b;
	}

	-- TEMPORARY: CONDITIONAL CODE STOPS IN-LINING IN CLIENTS (BUG1315)
--	if T has PackableType then {
--		new(n:Z):% == {
--			import from T;
--			assert(n >= 0);
--			AGAT("parraynew", n);
--			array(newPackedArray n, n);
--		}
--
--		new(n:Z, x:T):%	== {
--			assert(n >= 0);
--			AGAT("parraynew", n);
--			a := newPackedArray n;
--			for i in 0..prev n repeat setPackedArray!(a, i, x);
--			array(a, n);
--		}
--	}
--	else {
		new(n:Z):% == {
			assert(n >= 0);
			AGAT("parraynew", n);
			arr(array(Z)(0, n::SInt), n);
		}

		new(n:Z, x:T):%	== {
			assert(n >= 0);
			AGAT("parraynew", n);
			a := array(T)(x, n::SInt);
			for i in 0..prev n repeat set!(T)(a, i::SInt, x);
			arr(a, n);
		}
--	}

#if DEBUG
	-- TEMPORARY: CONDITIONAL CODE STOPS IN-LINING IN CLIENTS (BUG1315)
--	if T has PackableType then {
--		apply(x:%, n:Z):T == {
--			assert(n >= 0); assert(n < size x);
--			getPackedArray(pointer x, n);
--		}
--
--		set!(x:%, n:Z, y:T):T == {
--			assert(n >= 0); assert(n < size x);
--			setPackedArray!(pointer x, n, y);
--			y;
--		}
--	}
--	else {
		apply(x:%, n:Z):T == {
			assert(n >= 0); assert(n < size x);
			get(T)(data x, n::SInt);
		}

		set!(x:%, n:Z, y:T):T == {
			assert(n >= 0); assert(n < size x);
			set!(T)(data x, n::SInt, y);
		}
--	}
#else
	-- TEMPORARY: CONDITIONAL CODE STOPS IN-LINING IN CLIENTS (BUG1315)
--	if T has PackableType then {
--		apply(x:%, n:Z):T	== getPackedArray(pointer x, n);
--		set!(x:%, n:Z, y:T):T	== { setPackedArray!(pointer x,n,y); y }
--	}
--	else {
		-- TEMPORARY: DOES NOT OPTIMIZE IF 2 FUNCTIONS (BUG1182)
		-- local elt:(Arr, SInt) -> T	== get T;
		-- apply(x:%, n:Z):T		== elt(data x, n::SInt);
		apply(x:%, n:Z):T		== get(T)(data x, n::SInt);
		set!(x:%, n:Z, y:T):T		== set!(T)(data x, n::SInt, y);
--	}
#endif

	bracket(g:Generator T):% == {
		import from Z, List T;
		l:List T := [g];
		a:% := new(n := #l);
		for t in l for i in 0.. repeat a.i := t;
		a;
	}

	bracket(t:Tuple T):% == {
		import from Z;
		zero?(n := length t) => empty;
		a := new n;
		for i in 0..prev n repeat a.i := element(t, next i);
		a;
	}

	if T has PrimitiveType then {
		equal?(a:%, b:%, n:Z):Boolean == {
			import from T;
			assert(0 <= n);
			-- must go by increasing indices to avoid
			-- ArrayException for unequal arrays
			for i in 0..prev n repeat a.i ~= b.i => return false;
			true;
		}
	}
}


+++: Primitive arrays of entries of type $T$.
define PrimitiveArrayType(T:Type):Category == FiniteLinearStructureType T with {
	+++: Views a C array at pointer $p$ with nonnegative size $n$. Use this adapter
	+++: even though it is a no-op in release builds: debug builds require it for array
	+++: safety.
	array: (Pointer, Z) -> %;
	+++: Returns the C pointer corresponding to the primitive array. Use this adapter for C
	+++: calls even though it is a no-op in release builds; debug builds require it.
	pointer: % -> Pointer;
	+++: Creates $n$ uninitialized entries, where $n$ must be nonnegative.
	new: Z -> %;
	if T has SerializableType then {
		+++: Reads $n$ entries in binary form and returns their primitive array. The count
		+++: $n$ must be nonnegative.
		read: (BinaryReader, Z) -> %;
		+++: Writes the first $n$ entries in binary form and returns the writer after the
		+++: write. The count $n$ must be nonnegative.
		write: (BinaryWriter, %, Z) -> BinaryWriter;
	}
	+++: Ensures storage for $m$ entries, preserving the first $n$ old entries when
	+++: growing; new entries are uninitialized. Both sizes must be nonnegative. The
	+++: previous storage may be freed, so retain the result before using the old variable
	+++: again, as in a := resize!(a,n,m).
	resize!: (%, Z, Z) -> %;
	+++: Sorts the subarray $[a.n,…,a.m]$ in place using $x<y\iff f(x,y)$.
	sort!: (%, Z, Z, (T, T) -> Boolean) -> %;
	if T has TotallyOrderedType then {
		+++: Sorts the subarray $[a.n,…,a.m]$ in place using the ordering of $T$.
		sort!: (%, Z, Z) -> %;
	}
	default {
		if T has SerializableType then {
			read(p:BinaryReader, n:Z):% == {
				import from T;
				assert(n >= 0);
				zero? n => empty;
				f := firstIndex;
				a := new n;
				for m in 0..prev n repeat a(m+f) := << p;
				a;
			}

			write(p:BinaryWriter, a:%, n:Z):BinaryWriter == {
				import from T;
				assert(n >= 0);
				f := firstIndex;
				for m in 0..prev n repeat p := p << a(m+f);
				p;
			}
		}

		if T has TotallyOrderedType then {
			sort!(a:%, n:Z, m:Z):% == sort!(a, n, m, <$T);
		}

		sort!(a:%, n:Z, m:Z, less:(T, T) -> Boolean):% == {
			assert(n >= 0); assert(m >= 0);
			(s := m - n) <= 0 => a;
			s = 1 => {
				less(a.n, a.m) => a;
				swap!(a, n, m);
			}
			k := partition(a, n, m, less);
			sort!(a, n, k, less);
			sort!(a, next k, m, less);
		}

		local swap!(a:%, n:Z, m:Z):% == {
			t := a.n;
			a.n := a.m;
			a.m := t;
			a;
		}

		local partition(a:%, n:Z, m:Z, less:(T, T) -> Boolean):Z == {
			import from Boolean;
			assert(m > next n);
			r := n + (random()$Z mod next(m-n));
			swap!(a, r, n);		-- randomize the array
			x := a.n;		-- (random) pivot
			i := next n;
			j := m;
			while i < j repeat {
				while i<= m and ~less(x,a.i) repeat i := next i;
				if i > m then {		-- x = max(a[n..m])
					swap!(a, n, m);
					return prev m;
				}
				while j > n and ~less(a.j,x) repeat j := prev j;
				if i < j then {
					swap!(a, i, j);
					i := next i;
					j := prev j;
				}
			}
			j;
		}
	}
}
