---------------------------- sal_list.as ------------------------------------
--
-- This file defines basic lists
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Ch == Character;
	Z  == MachineInteger;
}


-- Historical documentation: List: Manuel Bronstein; 28/9/98; created.
-- Historical documentation: ListException: Manuel Bronstein; 10/7/2001; created.
-- Historical documentation: ListExceptionType: Manuel Bronstein; 10/7/2001; created.
-- Historical documentation: ListType: Manuel Bronstein; 9/7/2001; created.
+++: Lists of $T$, $1$-indexed and without bounds checking.
List(T:Type): ListType T == add {
	Rep == Record(elt:T, next:%);
	import from Rep;

	empty:%					== per nil;
	empty?(l:%):Boolean			== nil? rep l;
	apply(l:%, n:Z):T			== first(l + prev n);-- 1-indexd
	cons(x:T, l:%):%			== per [x, l];
	insert!(x:T, l:%):%			== cons(x, l);
	insert(x:T, l:%):%			== cons(x, l);
	firstIndex:Z				== 1;
	copy(l:%):%				== [x for x in l];
	map(f:T -> T)(l:%):%			== [f x for x in l];
	local comma:Ch				== char 44;
	local leftBracket:Ch			== char 91;
	local rightBracket:Ch			== char 93;
	append!(l:%, x:T):%			== append!(l, cons(x, empty));
	local setEntry!(l:%, e:T):T		== rep(l).elt := e;
	sort!(l:%, less:(T, T) -> Boolean):%	== sort!(l, #l, less);

	setFirst!(l:%, t:T):T == {
		import from Boolean;
		assert(~empty? l);
		rep(l).elt := t;
	}

	setRest!(l:%, s:%):% == {
		import from Boolean;
		assert(~empty? l);
		rep(l).next := s;
	}

	delete!(l:%, n:Z):% == {
		assert(1 <= n); assert(n <= #l);
		n = 1 => rest l;
		ll := l + prev prev n;
		setRest!(ll, rest rest ll);
		l;
	}

	copy!(m:%, l:%):% == {
		import from Boolean;
		ans := m;
		last:% := empty;
		while ~(empty? m or empty? l) repeat {
			setEntry!(m, first l);
			last := m;
			m := rest m;
			l := rest l;
		}
		if ~empty?(last) then setRest!(last, copy l);
		ans;
	}

	reverse!(l:%):% == {
		import from Boolean;
		empty? l => l;
		forward := rest l;
		setRest!(l, empty);
		while ~empty? forward repeat {
			t := rest forward;
			setRest!(forward, l);
			l := forward;
			forward := t;
		}
		l;
	}

	append!(l:%, s:%):% == {
		import from Boolean;
		ans := chase := l;
		while ~empty? l repeat {
			chase := l;
			l := rest l;
		}
		empty? chase => s;		-- l was empty at the start
		assert(empty? rest chase);
		setRest!(chase, s);
		ans;
	}

	map!(f:T -> T)(l:%):% == {
		import from Boolean;
		ll := l;
		while ~empty? l repeat {
			rep(l).elt := f first l;
			l := rest l;
		}
		ll;
	}

	new(n:Z, t:T):% == {
		l := empty;
		for i in 1..n repeat l := cons(t, l);
		l;
	}

	set!(l:%, n:Z, x:T):T == {
		assert(1 <= n); assert(n <= #l);
		r := rep(l + prev n);	-- 1-indexed so translate by n-1
		r.elt := x;
	}

	generator(l:%):Generator T == generate {
		import from Boolean;
		while ~empty? l repeat {
			yield first l;
			l := rest l;
		}
	}

	free!(l:%):() == {
		import from Boolean, Machine;
		while ~empty? l repeat {
			rec := rep l;
			l := rest l;
			dispose! rec;
		}
	}

	bracket(t:Tuple T):% == {
		import from Z;
		l := empty;
		for n in length(t)..1 by -1 repeat l := cons(element(t, n), l);
		l;
	}

	bracket(g:Generator T):% == {
		h := l := empty;
		for t in g repeat {
			temp := l;
			l := cons(t, empty);
			if empty? temp then h := l; else rep(temp).next := l;
		}
		h;
	}

	local sort!(l:%, n:Z, less:(T, T) -> Boolean):%	== {
		assert(n = #l);
		n < 2 => l;
		n = 2 => {
			less(first l, first rest l) => l;
			reverse! l;
		}
		-- break l in the middle (in-place)
		m := n quo 2;
		assert(m >= 1);
		t := l + prev m;	-- will be last elt of first-half
		l2 := rest t;		-- second half
		setRest!(t, empty);	-- break l into 2 pieces (l and l2)
		assert(#l = m); assert(#l2 = n - m);
		l := sort!(l, m, less);
		l2 := sort!(l2, n - m, less);
		merge!(l, l2, less);
	}

	-- l1 and l2 must be sorted in ascending order
	merge!(l1:%, l2:%, less:(T, T) -> Boolean):% == {
		import from Boolean;
		empty? l1 => l2;
		empty? l2 => l1;
		local l:%;
		if less(first l1, first l2)	then { l := l1; l1 := rest l1 }
						else { l := l2; l2 := rest l2 }
		t := l;
		while (~empty? l1) and (~empty? l2) repeat {
			if less(first l1, first l2) then {
				setRest!(t, l1);
				t := l1;
				l1 := rest l1;
			}
			else {
				setRest!(t, l2);
				t := l2;
				l2 := rest l2;
			}
		}
		setRest!(t, { empty? l1 => l2; l1 });
		l;
	}

	if T has PrimitiveType then {
		removeAll(t:T, l:%):% == {
			import from Boolean;
			while ~empty?(l) and t = first l repeat l := rest l;
			empty? l => l;
			assert(~empty? l); assert(t ~= first l);
			cons(first l, removeAll(t, rest l));
		}

		remove(t:T, l:%):% == {
			empty? l => l;
			t = first l => rest l;
			cons(first l, remove(t, rest l));
		}

		remove!(t:T, l:%):% == {
			import from Boolean;
			remove!(t, l, true);
		}

		removeAll!(t:T, l:%):% == {
			import from Boolean;
			remove!(t, l, false);
		}

		local remove!(t:T, l:%, once?:Boolean):% == {
			empty? l => l;
			if t = first l then {
				l := rest l;
				once? => return l;
				while ~empty?(l) and t=first l repeat l:=rest l;
				empty? l => return l;
			}
			assert(~empty? l); assert(t ~= first l);
			ans := l;
			while ~empty?(rest l) repeat {
				if t = first rest l then {
					setRest!(l, rest rest l);
					once? => return ans;
				}
				l := rest l;
			}
			ans;
		}

		linearSearch(t:T, l:%, start:Z):(Boolean, Z, T) == {
			assert(start >= 1);
			(l, n) := find(t, l + prev start);
			empty? l => (false, n, t);
			(true, n, first l);
		}

		find(t:T, l:%):(%, Z) == {
			import from Boolean;
			while ~empty? l for n in firstIndex.. repeat {
				t = first l => return(l, n);
				l := rest l;
			}
			(empty, prev firstIndex);
		}

		(l1:%) = (l2:%):Boolean == {
			while ~empty?(l1) repeat {
				empty? l2 or (first l1 ~= first l2) =>
								return false;
				l1 := rest l1;
				l2 := rest l2;
			}
			empty? l2;
		}
	}

	first(l:%):T == {
		import from Boolean;
		assert(~empty? l);
		rep(l).elt;
	}

	rest(l:%):% == {
		import from Boolean;
		assert(~empty? l);
		rep(l).next;
	}

	(l:%) + (n:Z):% == {
		assert(0 <= n); assert(n <= #l);
		for i in 1..n repeat l := rest l;
		l;
	}

	#(l:%):Z == {
		import from Boolean;
		n:Z := 0;
		while ~empty?(l) repeat { l := rest l; n := next n; }
		n::Z;
	}

	reverse(l:%):% == {
		rl := empty;
		for x in l repeat rl := cons(x, rl);
		rl;
	}

	split!(l:%, pred?:T -> Boolean):(%, %) == {
		empty? l => (empty, empty);
		(l1, l2) := split!(rest l, pred?);
		pred? first l => {
			setRest!(l, l1);
			(l, l2);
		}
		setRest!(l, l2);
		(l1, l);
	}

	if T has OutputType then {
		(p:TextWriter) << (l:%):TextWriter == {
			import from Character, Boolean, T;
			p := p << leftBracket;
			if ~empty?(l) then {
				p := p << first l;
				while ~empty?(l := rest l) repeat
					p := p << comma << first l;
			}
			p << rightBracket;
		}
	}

	if T has SerializableType then {
		<< (p:BinaryReader):% == {
			import from Z, T;
			l:% := empty;
			n:Z := << p;			-- read size first
			for i in 1..n repeat l := cons(<< p, l);
			reverse! l;
		}
	}

	if T has InputType then {
		<< (p:TextReader):% == {
			import from Character, Z, T;
			local c:Character;
			while space?(c := << p) or c = newline repeat {};
			c ~= leftBracket => throw SyntaxException;
			-- watch for the empty list ([] or [   ])
			while space?(c := << p) or c = newline repeat {};
			c = rightBracket => empty;
			push!(c, p);
			l := empty;
			c := comma;
			while c = comma repeat {
				l := cons(<< p, l);
				while space?(c := <<p) or c = newline repeat {};
			}
			c = rightBracket => reverse! l;
			push!(c, p);
			throw SyntaxException;
		}
	}
}

+++: ListException is an exception type thrown by list access.
+++:
+++: ~~~aldor
+++: throw ListException
+++: try ... catch E in { E has ListExceptionType => ... }
+++: ~~~
ListException: ListExceptionType == add;

+++: Exceptions raised by list access.
define ListExceptionType:Category == with;


+++: Lists with entries of type $T$.
define ListType(T:Type): Category == Join(BoundedFiniteLinearStructureType T,
					DynamicDataStructureType T) with {
	+++: Returns the tail beginning at element $n+1$ without copying: $l+0$ is $l$,
	+++: $l+1$ starts at its second element, and so on. For example,
	+++: $[1,2,3,4,5]+2=[3,4,5]$.
	+: (%, Z) -> %;
	+++: Appends element $x$ to $l$ and returns the resulting list. The first list is
	+++: modified without copying. Retain the returned list before using the old variable
	+++: again, as in `l := append!(l, x)`.
	append!: (%, T) -> %;
	+++: Appends the entries of the second list to the first and returns the resulting list.
	+++: The first list is modified without copying. Retain the returned list before using
	+++: the old variable again, as in `l := append!(l, x)`.
	append!: (%, %) -> %;
	+++: Prepends $x$ to $l$ without copying $l$.
	cons: (T, %) -> %;
	+++: Returns $l$ with element $l.n$ removed, without copying the list.
	delete!: (%, Z) -> %;
	if T has PrimitiveType then {
		+++: Returns (b,i). If $t$ occurs in $l$, $i$ is its first position and $b$
		+++: is the tail starting at that entry. Otherwise $b$ is empty and $i$ is
		+++: undefined. No copy is made, so a nonempty $b$ shares data with $l$. The list
		+++: need not be sorted; expected complexity is linear in its size. Repeated searches
		+++: can find every occurrence, as in this example with machine-integer lists.
		+++:
		+++: ~~~aldor
		+++: l1 := [1,6,2,5,3,7,2,4];
		+++: (l2, n) := find(2, l1);       -- l2 = [2,5,3,7,2,4], n = 3
		+++: (l3, n) := find(2, rest l2);  -- l3 = [2,4], n = 4
		+++: (l4, n) := find(2, rest l3);  -- l4 = empty
		+++: ~~~
		find: (T, %) -> (%, Z);
	}
	+++: Returns the first entry of a nonempty list.
	first: % -> T;
	+++: Merges two lists sorted using $x<y\iff f(x,y)$, retaining all their elements in
	+++: that order. No copies are made: both input lists may be modified. Retain the
	+++: returned list before reusing either old variable.
	merge!: (%, %, (T, T) -> Boolean) -> %;
	if T has TotallyOrderedType then {
		TotallyOrderedType;
		+++: Merges two lists sorted using the ordering of $T$, retaining all their elements
		+++: in that order. No copies are made: both input lists may be modified. Retain the
		+++: returned list before reusing either old variable.
		merge!: (%, %) -> %;
	}
	+++: Returns the tail of a nonempty list after its first entry, without copying it.
	rest: % -> %;
	+++: Returns a copy with the entries in reverse order.
	reverse: % -> %;
	+++: Reverses the list in place without copying it. Retain the returned list before
	+++: using the old variable again, as in `l := reverse! l`.
	reverse!: % -> %;
	+++: Replaces the first entry of a nonempty list by $t$, returning $t$. The list
	+++: is modified without copying.
	setFirst!: (%, T) -> T;
	+++: Replaces the tail of a nonempty list by $t$, producing [first(l),t], and returns
	+++: $t$. The list is modified without copying.
	setRest!: (%, %) -> %;
	+++: Sorts $l$ in place using $x<y\iff f(x,y)$. When $T$ has
	+++: TotallyOrderedType, $f$ is optional and its ordering is used. No copy is made;
	+++: retain the returned list before using the old variable again, as in `l := sort! l`.
	sort!: (%, (T, T) -> Boolean) -> %;
	if T has TotallyOrderedType then sort!: % -> %;
	+++: Partitions $l$ into lists $l_t$ and $l_f$ containing respectively the
	+++: entries for which $f$ is true and false. The original list is destroyed: no new
	+++: list is allocated, and its nodes are relinked into the two results.
	split!: (%, T -> Boolean) -> (%, %);
	default {
		if T has TotallyOrderedType then {
			sort!(a:%):%		== sort!(a, <$T);
			merge!(a:%, b:%):%	== merge!(a, b, <$T);

			(a:%) < (b:%):Boolean ==  {
				import from T;
				while (~empty? a) and (~empty? b) repeat {
					first(a) ~= first(b) =>
						return(first(a) < first(b));
					a := rest a;
					b := rest b;
				}
				empty?(a) and ~empty?(b);
			}
		}
	}
}

extend Generator(T:Type):with {
	concat: List % -> %;
	interlacing: List % -> %;
} == add {
	-- 1.0.1 COMPILER BUG: DOES NOT COMPILE UNLESS THE CODE IS IN A
	-- SEPARATE PACKAGE
	interlacing(l:List %):% == workAround(l)$CompilerBugWorkAround(T);
	concat(l:List %):% == workAround0(l)$CompilerBugWorkAround(T);
}

local CompilerBugWorkAround(T:Type):with {
	workAround: List Generator T -> Generator T;
	workAround0: List Generator T -> Generator T;
} == add {
	-- WOULD LIKE TO USE a TRY/CATCH for a GeneratorExceptionType INSTEAD
	-- OF Partial T, BUT THE 1.0.1 COMPILER PRODUCES TRASH ON SUCH CODE
	workAround(l:List Generator T):Generator T == generate {
		import from Partial T;
		cont?:Boolean := true;
		while cont? repeat for g in l while cont? repeat {
			u := partialNext! g;
			if failed? u then cont? := false; else yield retract u;
		}
	}

	workAround0(l:List Generator T):Generator T == generate {
		for g in l repeat for t in g repeat yield t;
	}
}

