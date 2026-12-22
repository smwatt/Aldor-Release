---------------------------- sal_bsearch.as -------------------------------
--
-- This file provides a fairly generic binary search for structures or int's.
--
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"


-- Historical documentation: BinarySearch: Manuel Bronstein; 28/9/98; moved from sumit to
-- salli and adapted.
+++: Binary search over an integer-like index space $R$, with target values in $S$.
BinarySearch(R:IntegerType, S:TotallyOrderedType): with {
	+++: Searches for $s$ among $f(a),…,f(b)$, where $f$ is monotonically
	+++: increasing. Returns (found?, r), with $s=f(r)$ when found? is true. Otherwise:
	+++: - if $r < a$, then $s < f(a)$ or $b < a$;
	+++: - if $r ≥ b$, then $s > f(b)$;
	+++: - if $a ≤ r < b$, then $f(r) < s < f(r+1)$.
	binarySearch: (S, R -> S, R, R) -> (Boolean, R);
} == add {
	binarySearch(s:S, f:R -> S, a:R, b:R):(Boolean, R) == {
		b < a or s < (fa := f a) => (false, prev a);
		fb := f b;
		two:R := 1 + 1;
		while fb < fa repeat {	-- only happens on overflow for f b
			b := (a + b) quo two;
			fb := f b;
		}
		s > fb => (false, b);
		s = fa => (true, a);
		s = fb => (true, b);
		while (m := (a + b) quo two) > a and m < b repeat {
			fm := f m;
			while fm < fa repeat {	-- overflow for f m
				m := (a + m) quo two;
				fm := f m;
			}
			s = fm => return (true, m);
			if s < fm then b := m; else a := m;
		}
		(false, a);
	}
}
