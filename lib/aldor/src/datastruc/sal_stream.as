---------------------------- sal_stream.as ----------------------------------
--
-- This file defines streams with base-translations.
-- Those streams are 0-indexed and carry-out bound-checking.
--
-- Copyright (c) Manuel Bronstein 2000
-- Copyright (c) INRIA 2000, Version 29-10-98
-- Logiciel Salli ©INRIA 2000, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	A  == PrimitiveArray;
	Z  == MachineInteger;
}


-- Historical documentation: Stream: Manuel Bronstein; 28/3/2000; created.
-- Historical documentation: Stream: Manuel Bronstein; 30/1/2003; added interlacing.
+++: Streams of entries of type $T$, $0$-indexed with bounds checking.
Stream(T:Type): LinearStructureType T with {
	if T has OutputType then OutputType;
	+++: Returns the number of entries already computed.
	#: % -> Z;
	+++: Returns $(-1, \failed)$ if the stream is not known to be eventually constant;
	+++: otherwise returns $(n≥0,[t])$ with $s.k=s.n=t$ for $k≥ n$.
	constant: % -> (Z, Partial T);
	+++: Iterates over the entries indefinitely. Supply a termination condition inside the
	+++: loop or alongside the generator to ensure termination. This example prints the
	+++: nonnegative integer squares smaller than $1000$.
	+++:
	+++: ~~~aldor
	+++: 	import from MachineInteger, Stream MachineInteger;
	+++: 	s := stream(0, (n:MachineInteger):MachineInteger +-> n^2);
	+++: 	for x in s while x < 1000 repeat { stdout << x << newline; }
	+++: ~~~
	generator: % -> Generator T;
	+++: Interlaces streams $s_i=t_{i1},t_{i2},\dots$ to produce
	+++: $t_{11},t_{21},\dots,t_{n1},t_{12},t_{22},\dots,t_{n2},\dots$.
	interlacing: List % -> %;
	+++: Lifts $f$ to the mapping that replaces stream entries by `[f(x) for x in s]`. The
	+++: stream is modified in place without copying.
	map!: (T -> T) -> % -> %;
	+++: Creates the stream $[t,f(t),f^2(t),…]$.
	orbit: (T, T -> T) -> %;
	+++: Creates the constant stream $[t,t,t,…]$. Constant streams store their
	+++: eventual value only once, regardless of how many entries are requested.
	stream: T -> %;
	+++: Creates a stream by successive calls to $f()$. This need not be constant: calls
	+++: may modify their environment. Constant or eventually constant streams do not repeatedly store
	+++: their constant value and are therefore preferable. For example,
	+++: `stream(0)` stores only one value no matter how many values
	+++: are requested, while `stream(():MachineInteger +-> 0)` stores
	+++: $n$ times $0$ when its $\sth{n}$ element is requested.
	stream: (() -> T) -> %;
	+++: Creates $[g(n),g(n+1),g(n+2),…]$. The function $g$ must be defined for
	+++: every index $k≥ n$, even if particular entries will later be set explicitly.
	stream: (Z, Z -> T) -> %;
	+++: Creates a stream $s$ with $s_k=h(k,s)$ for every $k\ge0$. The callback can
	+++: use the already computed prefix of $s$ and must be defined for all nonnegative
	+++: indices, even if entries will later be set explicitly.
	+++:
	+++: This example computes the first ten Fibonacci entries and prints the last of them.
	+++:
	+++: ~~~aldor
	+++: 	import from MachineInteger, AldorInteger, Stream AldorInteger;
	+++: 	fib(n:MachineInteger, f:Stream AldorInteger):AldorInteger == {
	+++: 		n = 0 or n = 1 => 1;
	+++: 		f(n-1) + f(n-2);
	+++: 	}
	+++: 	sfib := stream fib;
	+++: 	a := sfib.9;	-- computes sfib.0 to sfib.9
	+++: 	stdout << a << newline;
	+++: ~~~
	stream: ((Z, %) -> T) -> %;
	+++: Creates $[g(n),g(n+1),…,g(m-1),t,t,t,…]$. The function $g$ must be
	+++: defined for every $n≤ k<m$, even if particular entries will later be set
	+++: explicitly. Eventually constant streams do not store the repeated tail value again.
	stream: (Z, Z -> T, Z, T) -> %;
	+++: Creates the stream of entries produced by gen, followed by an infinite constant
	+++: tail of $t$ if the generator terminates. The repeated tail value is stored only
	+++: once.
	stream: (Generator T, T) -> %;
	+++: Creates the stream of at most the first $m$ entries produced by gen, followed by
	+++: an infinite constant tail of $t$. The count $m$ must be nonnegative. The
	+++: repeated tail value is stored only once.
	stream: (Generator T, Z, T) -> %;
} == add {
	-- ncnst = value is constant for index >= ncnst >= 0
        --         value is not constant if ncnst < 0
	-- elts = number of elements computed (arr.0 to arr(elts-1))
	-- szarr = allocated size of arr
	-- arr = actual data
	-- calling fun() computes the next element
	Rep == Record(ncnst:Z,cval:Partial T,elts:Z,szarr:Z,arr:A T,fun:()->T);

	firstIndex:Z		== 0;
	local func(s:%):() -> T	== { import from Rep; rep(s).fun; }
	#(s:%):Z		== { import from Rep; rep(s).elts; }
	local data(s:%):A T	== { import from Rep; rep(s).arr; }
	local size(s:%):Z	== { import from Rep; rep(s).szarr; }
	local constFrom(s:%):Z	== { import from Rep; rep(s).ncnst; }
	empty?(s:%):Boolean	== false;
	stream(n:Z, f:Z -> T):%	== stream iter(f, n);
	stream(t:T):%		== stream(0, (n:Z):T +-> t, 0, t);
	bracket(g:Generator T):%== stream(():T +-> next! g);
	stream(g:Generator T, t:T):%	== { import from Z; streamgen(g,-1,t) }
	local setFunc!(s:%, f:()->T):%	== { import from Rep; rep(s).fun:=f;s }
	local constVal(s:%):Partial T	== { import from Rep; rep(s).cval; }
	constant(s:%):(Z, Partial T)	== (constFrom s, constVal s);

	-- m = max number of terms to compute from g
	stream(g:Generator T, m:Z, t:T):% == {
		assert(m >= 0);
		zero? m => stream t;
		setConst!(streamgen(g, m, t), m, t);
	}

	-- m = max number of terms to compute from g or -1 (forever)
	local streamgen(g:Generator T, m:Z, t:T):% == {
		s := stream(nil$Pointer pretend (() -> T));
		h := compose(s, g, m, t);
		setFunc!(s, ():T +-> next! h);
	}

	-- m = max number of terms to compute from g or -1 (forever)
	local compose(s:%, g:Generator T, m:Z, t:T):Generator T == generate {
		n:Z := 0;
		for x in g while (m < 0 or n < m) repeat {
			n := next n;
			yield x;
		}
		setConst!(s, n, t);
		repeat yield t;
	}

	local setConst!(s:%, n:Z, t:T):% == {
		import from Rep;
		rep(s).cval := [t];
		rep(s).ncnst := n;
		s;
	}

	interlacing(l:List %):% == {
		import from Generator T, List Generator T;
		assert(~empty? l);
		[interlacing [generator s for s in l]];
	}

	map!(f:T -> T):% -> % == {
		(s:%):% +-> {
			import from Boolean, Z, Partial T, A T;
			n := prev(#s);
			a := data s;
			for i in 0..n repeat a.i := f(a.i);
			u := constVal s;
			if ~failed?(u) then
				setConst!(s, constFrom s, f retract u);
			g := func s;
			setFunc!(s, ():T +-> f g());
		}
	}

	stream(f:() -> T):% == {
		import from A T, Partial T;
		stream(empty, -1, failed, 0, 0, f);
	}

	stream(n:Z, f:Z -> T, m:Z, t:T):% == {
		import from Partial T, A T;
		stream(empty, max(m - n, 0), [t], 0, 0, iter(f, n, m, t));
	}

	stream(f:(Z, %) -> T):%	== {
		s := stream(nil$Pointer pretend (() -> T));
		setFunc!(s, iter(f, 0, s));
	}

	local stream(a:A T, n:Z, t:Partial T, e:Z, s:Z, f:() -> T):% == {
		import from Rep;
		per [n, t, e, s, a, f];
	}

	local iter(f:T -> T, a:T):() -> T == {
		b := a;
		():T +-> { free b := f b; b }
	}

	local iter(f:Z -> T, n:Z):() -> T == {
		m := n;
		():T +-> { a := f m; free m := next m; a }
	}

	local iter(f:Z -> T, n:Z, m:Z, t:T):() -> T == {
		p := n;
		():T +-> { a := { p >= m => t; f p }; free p := next p; a }
	}

	local iter(f:(Z, %) -> T, n:Z, s:%):() -> T == {
		m := n;
		():T +-> { a := f(m, s); free m := next m; a }
	}

	orbit(t:T, f:T -> T):%	== {
		import from Z, A T, Partial T;
		a := new 1;
		a.0 := t;
		stream(a, -1, failed, 1, 1, iter(f, t));
	}

	generator(s:%):Generator T == generate {
		import from Z;
		for i in 0.. repeat yield s.i;
	}

	-- want to be able to access s.k after resize
	local resize!(s:%, k:Z):() == {
		import from Rep, A T;
		if (sz := size s) <= k then {
			a := data s;
			-- make sure that a is at least doubled
			m := max(next k, sz + sz);
			a := resize!(a, sz, m);
			rep(s).arr := a;
			rep(s).szarr := m;
		}
	}

	apply(s:%, n:Z):T == {
		import from Rep, A T;
		assert(n >= 0);
		f := func s;
		if (m := constFrom s) >= 0 and n > m then n := m;
		resize!(s, n);
		a := data s;
		itm := #s;
		-- elts must be set before f() is called
		-- since f() could recursively ask for previous elements
		rep(s).elts := max(itm, next n);
		for j in itm..n repeat a.j := f();
		a.n;
	}

	set!(s:%, n:Z, t:T):T == {
		import from Rep, A T, Partial T;
		assert(n >= 0);
		x := s.n;
		(m, u) := constant s;
		m >= 0 and n >= m => {
			resize!(s, n);	-- force resizing beyond constant
			c := retract u;
			a := data s;
			itm := #s;
			for j in itm..prev n repeat a.j := c;
			rep(s).elts := max(itm, next n);
			rep(s).ncnst := next n;
			a.n := t;
		}
		data(s)(n) := t;
	}

	free!(s:%):() == {
		import from A T, Rep;
		free! data s;
		dispose! rep s;
	}

	if T has OutputType then {
		(p:TextWriter) << (s:%):TextWriter == {
			import from String, Boolean, T, Partial T;
			p := p << "[";
		       	if (n := #s) > 0 then {
				p := p << s.0;
				for i in 1..prev n repeat p := p << "," << s.i;
				p := p << ",";
			}
			(m, u) := constant s;
			m < 0 => p << "...]";
			if n <= m then p := p << "...";
			p << "(" << retract u << ")]";
		}
	}

	if T has PrimitiveType then {
		equal?(s:%, t:%, n:Z):Boolean == {
			import from T;
			assert(n >= 0);
			-- must go by increasing indices to avoid
			-- extra calculations for unequal streams
			for i in 0..prev n repeat { s.i ~= t.i => return false }
			true;
		}
	}
}

#if ALDORTEST
---------------------- test sal_stream.as --------------------------
#include "aldor"
#include "aldortest"

macro Z == MachineInteger;

genfib(n:Z, f:Stream Z):Z == {
	n = 0 or n = 1 => 1;
	f(n-1) + f(n-2);
}

local fib():Boolean == {
	import from Z, Stream Z;
	s := stream genfib;
	s.20 = 10946;
}

stderr << "Testing sal__stream..." << newline;
aldorTest("fib", fib);
stderr << newline;
#endif

