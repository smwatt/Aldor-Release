----------------------------- sal_llist.as -------------------------------------
--
-- sortedlist.as: A basic constructor for sorted lists.
--
--  Copyright (c) 1990-2007 Aldor Software Organization Ltd (Aldor.org).
-- Copyright: INRIA, and University of Lille I, 2001
-- Copyright: Marc Moreno Maza
--------------------------------------------------------------------------------

#include "aldor"

macro Z == MachineInteger;


-- Historical documentation: SortedList: Marc Moreno Maza; 23/5/2001; created.
-- Historical documentation: SortedList: Manuel Bronstein; 24/3/2004; fixed bugs 1357 and
-- 1358 (remove!).
+++: Sorted lists whose entries belong to the partially ordered type $T$. Duplicate
+++: entries are allowed.
SortedList(T: PartiallyOrderedType):
	Join(BoundedFiniteLinearStructureType T, DynamicDataStructureType T) ==
		List T add {
	Rep == List(T);
	import from T, Rep;

	bracket(g:Generator T):% == {
		x: % := empty;
		for t in g repeat x := insert!(t, x);
		x;
	}

	bracket(t:Tuple T):% == {
		import from Z;
		x: % := empty;
		for i in 1..length t repeat x := insert!(element(t, i), x);
		x;
	}

	insert(t:T, x:%) : % == {
		empty? x => per cons(t,empty);
		l := rep x;
		t <= first(l) => per(cons(t,l)) ;  
		headNewl : Rep := [first(l)];
		newl : Rep := headNewl;  
		while (not empty?(l := rest l)) and not (t < first(l)) repeat {
			setRest!(headNewl,[first(l)]);
			headNewl := rest headNewl;
		}
		setRest!(headNewl,cons(t,l));
		per newl;
	}          

	local cons!(t:T, lt: Rep): Rep == {
		import from Boolean;
		assert(~empty? lt);
		l:Rep := [first lt];
		setRest!(l, rest lt);
		setRest!(lt, l);
		setFirst!(lt, t);
		lt;
	}

	insert!(t:T, x:%) : % == {
		empty? x => per cons(t,empty);
		l := rep x;
		t <= first(l) => per cons!(t,l);
		while (not empty?(l)) and not (t < first(l)) repeat {  
			m := l;
			l := rest l;
		}
		setRest!(m,cons(t,l));
		x;
	}

	remove(t:T,x:%) : % == {
		empty? x => x;
		l := rep x;
		t < first(l) => x;
		t = first(l) => per rest l;
		headNewl : Rep := [first(l)];
		newl : Rep := headNewl;  
		while (not empty?(l := rest l)) and not (t < first(l)) repeat {
			if (t = first(l)) then {
				setRest!(headNewl, rest l);
				return per newl;
			}
			else {
				setRest!(headNewl,[first(l)]);
				headNewl := rest headNewl;
			}
		}
		setRest!(headNewl,l);
		per newl;
	}   

	removeAll(t:T,x:%) : % == {
		empty? x => x;
		l := rep x;
		t < first(l) => x;
		while (not empty?(l)) and (t = first(l)) repeat l := rest(l);
		empty? l => return per l;
		headNewl : Rep := [first(l)];
		newl : Rep := headNewl;  
		while (not empty?(l := rest l)) and not (t < first(l)) repeat {
			if (t ~= first(l)) then {
				setRest!(headNewl,[first(l)]);
				headNewl := rest headNewl;
			}
		}
		setRest!(headNewl,l);
		per newl;
	}   

	remove!(t:T,x:%) : % == {
		import from Boolean;
		empty? x => x;
		l := rep x;
		t < first(l) => x;
		t = first l => per rest l;
		-- m:Rep := empty;     -- MB: fix to bugs 1357 and 1358
		m := l;
		while (not empty?(l := rest l)) and not (t < first(l)) repeat {
			if t = first(l) then {
				assert(~empty? m);
				setRest!(m, rest l);
				return x;
			}
			else m := l;
		}
		x;
	}   

	removeAll!(t:T,x:%) : % == {
		import from Boolean;
		empty? x => x;
		l := rep x;
		t < first(l) => x;
		while (not empty?(l)) and (t = first(l)) repeat l := rest(l);
		ans := per l;
		empty? l => ans;
		-- m:Rep := empty;     -- MB: fix to bugs 1357 and 1358
		m := l;
		while (not empty?(l := rest l)) and not (t < first(l)) repeat {
			if t = first(l) then {
				assert(~empty? m);
				setRest!(m, rest l);
			}
			else m := l;
		}
		ans;
	}   

	member?(t:T, x:%): Boolean == {
		empty? x => false;
		l := rep x;
		while ((not empty?(l)) and (t > first(l))) repeat l :=  rest l;
		while ((not empty?(l)) and not(t < first(l))) repeat {
			if (t = first(l)) then return true;
			l :=  rest l;
		}
		false;
	}

	findAll(t:T, x:%): Generator Cross(Z, T) == generate {
		l := rep x;
		n:Z := 1;
		while ((not empty?(l)) and (t > first(l))) repeat {
			l :=  rest l;
			n := next n;
		}
		while ((not empty?(l)) and (not(t < first(l)))) repeat {
			if (t = first(l)) then yield(n, t);
			l :=  rest l;
			n := next n;
		}
	}

	linearSearch(t:T, x:%, n:Z): (Boolean, Z, T) == {
		assert(n >= firstIndex);
		l := rep x;
		for i in 1..prev n repeat {
			empty? l => return (false, n, t);
			l := rest l;
		}
		empty? l => (false, n, t);
		while ((not empty?(l)) and (t > first(l))) repeat {
			l :=  rest l;
			n := next n;
		}
		while ((not empty?(l)) and (not(t < first(l)))) repeat {
			if (t = first(l)) then return (true, n, first(l));
			l :=  rest l;
			n := next n;
		}
		(false, n, t);
	}
}

