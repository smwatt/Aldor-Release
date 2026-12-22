------------------------   sit_matcat.as   -----------------------
-- Copyright (c) Marco Codutti 1995
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1995
-----------------------------------------------------------------------------

#include "algebra"

macro {
	I == MachineInteger;
	V == Vector;
}


-- Historical documentation: MatrixCategory: Marco Codutti; 12 may 95; created.
-- Historical documentation: MatrixCategory: Manuel Bronstein; 1/12/1999; redesigned.
-- Historical documentation: MatrixCategory: Manuel Bronstein; 19/7/2002; added
-- diagonal(a,n) and scalar?.
-- Historical documentation: MatrixCategory2: Manuel Bronstein; 8/9/2004; created.
+++: A common category for matrices of arbitrary sizes with
+++: coefficients in $R$. They are $1$-indexed and whether they do bound checking
+++: depends on each particular matrix type.
define MatrixCategory(R: Join(ArithmeticType, ExpressionType)): Category ==
	Join(CopyableType, LinearArithmeticType R) with {
	if R has SerializableType then SerializableType;
	+++: Returns the vector $A v$.
	+++:
	+++: $v$ denotes a vector.
	*:              (%,V R) -> V R;
	+++: Returns the matrix with the tuple vectors as successive columns.
	bracket: Tuple V R -> %;
	+++: Returns the matrix with the generated vectors as successive columns.
	bracket: Generator V R -> %;
	+++: Returns the entry in row $n$ and column $m$.
	apply:          (%,I,I) -> R;
	+++: Returns the submatrix with top-left entry $A(n,m)$, $r$ rows and $c$
	+++: columns.
	apply:          (%,I,I,I,I) -> %;
	+++: Returns the submatrix at the intersections of the supplied row and column index
	+++: arrays, in their given order.
	apply:		(%, Array I, Array I) -> %;
	+++: Replaces column $j_1$ of $A$ in place by $c_1 A_{*,j_1}+c_2 A_{*,j_2}$.
	colCombine!:	 (%,R,I,R,I) -> %;
	+++: Replaces column $j_1$ in place by $c_1 A_{*,j_1}+c_2 A_{*,j_2}$, restricted
	+++: to rows $i_1$ through $i_2$ inclusive.
	colCombine!:	 (%,R,I,R,I,I,I) -> %;
	+++: Replaces column $j_1$ in place by applying $f$ pointwise to columns $j_1$
	+++: and $j_2$.
	colCombine!:    (%,(R,R)->R,I,I) -> %;
	+++: Replaces column $j_1$ in place by applying $f$ pointwise to columns $j_1$
	+++: and $j_2$, restricted to rows $i_1$ through $i_2$ inclusive.
	colCombine!:    (%,(R,R)->R,I,I,I,I) -> %;
	+++: Replaces row $i_1$ of $A$ in place by $c_1 A_{i_1,*}+c_2 A_{i_2,*}$.
	rowCombine!:	 (%,R,I,R,I) -> %;
	+++: Replaces row $i_1$ in place by $c_1 A_{i_1,*}+c_2 A_{i_2,*}$, restricted to
	+++: columns $j_1$ through $j_2$ inclusive.
	rowCombine!:	 (%,R,I,R,I,I,I) -> %;
	+++: Replaces row $i_1$ in place by applying $f$ pointwise to rows $i_1$ and
	+++: $i_2$.
	rowCombine!:    (%,(R,R)->R,I,I) -> %;
	+++: Replaces row $i_1$ in place by applying $f$ pointwise to rows $i_1$ and
	+++: $i_2$, restricted to columns $j_1$ through $j_2$ inclusive.
	rowCombine!:    (%,(R,R)->R,I,I,I,I) -> %;
	+++: Exchanges columns $j_1$ and $j_2$ in place.
	colSwap!:	(%,I,I) -> %;
	+++: Exchanges columns $j_1$ and $j_2$ in place, restricted to rows $i_1$
	+++: through $i_2$ inclusive.
	colSwap!:	(%,I,I,I,I) -> %;
	+++: Exchanges rows $i_1$ and $i_2$ in place.
	rowSwap!:	(%,I,I) -> %;
	+++: Exchanges rows $i_1$ and $i_2$ in place, restricted to columns $j_1$
	+++: through $j_2$ inclusive.
	rowSwap!:	(%,I,I,I,I) -> %;
	+++: Returns column $n$ as a vector.
	column: (%, I) -> V R;
	+++: Returns row $n$ as a vector.
	row: (%, I) -> V R;
	+++: Generates the columns in succession.
	columns: % -> Generator V R;
	+++: Generates the rows in succession.
	rows: % -> Generator V R;
	+++: Returns the companion matrix
	+++:
	+++: $$
	+++: \pmatrix{
	+++: 0 &        &   &   &  r_1  \cr
	+++: a & \ddots &   &   &  r_2  \cr
	+++:   & \ddots &   &   &  r_3  \cr
	+++:   &        &   &   & \vdots\cr
	+++:   &        &   & a &  r_n  \cr
	+++: }
	+++: $$
	+++:
	+++: See diagonal.
	+++:
	+++: $r_1,…,r_n$ denote entries. $a$ denotes a subdiagonal entry (optional,
	+++: default is $1$).
	companion:	(V R, a:R == 1) -> %;
	+++: Returns the diagonal matrix with diagonal entries $r_1,…,r_n$ from the
	+++: vector.
	+++:
	+++: See companion, one?.
	diagonal:	V R -> %;
	+++: Returns an $n\times n$ diagonal matrix with $r$ on its diagonal.
	diagonal:	(R, I) -> %;
	+++: Tests whether the matrix is diagonal.
	diagonal?:	% -> Boolean;
	+++: Tests whether the matrix is diagonal with the same entry everywhere on its
	+++: diagonal.
	scalar?:	% -> Boolean;
	+++: Tests whether the matrix is square.
	square?:	% -> Boolean;
	+++: The number of rows and columns in A
	+++:
	+++: See numberOfColumns,numberOfRows.
	dimensions:     % -> (I,I);
	+++: Returns the map taking $[v_1,…,v_n]$ to the square matrix
	+++:
	+++: $$
	+++: \pmatrix{
	+++: v_1    & … &   v_n  \cr
	+++: f(v_1) & … & f(v_n) \cr
	+++: \vdots &        & \vdots \cr
	+++: f^{n-1}(v_1) & … & f^{n-1}(v_n) \cr
	+++: }.
	+++: $$
	map:		(R -> R) -> V R -> %;
	+++: Returns the map applying $f$ pointwise to a matrix.
	map:		(R -> R) -> % -> %;
	+++: Returns the map applying $f$ pointwise to a matrix in place, without making a
	+++: copy.
	map!:		(R -> R) -> % -> %;
	+++: Returns the number of columns.
	+++:
	+++: See dimensions.
	numberOfColumns:	% -> I;
	+++: Returns the number of rows.
	numberOfRows:		% -> I;
	+++: Returns the $n\times n$ identity matrix.
	+++:
	+++: See diagonal?, zero, zero?.
	one:           I -> %;
	+++: Tests whether the matrix is an identity matrix.
	one?:		% -> Boolean;
	if R has Ring then {
		+++: Returns a random matrix with random dimensions.
		random: () -> %;
		+++: Returns a random matrix with $n$ rows and $m$ columns.
		random: (I,I) -> %;
	}
	+++: Sets $A(n,m)$ to $c$ and returns $c$.
	+++:
	+++: $n, m$ denote indices. $c$ denotes an entry.
	set!:          (%,I,I,R) -> R;
	+++: Inserts $B$ as a submatrix of $A$ starting at $A(n,m)$ and returns $B$.
	+++:
	+++: $n, m$ denote indices.
	setMatrix!:	(%,I,I,%) -> %;
	+++: Returns $A \otimes B$, i.e. the matrix satisfying
	+++: $(A \otimes B) (u \otimes v) = A u \otimes B v$ for all vectors $u,v$.
	tensor: (%, %) -> %;
	+++: Returns the transpose of the vector as a row matrix.
	transpose:	V R -> %;
	+++: Returns the transpose of the matrix.
	transpose:	% -> %;
	+++: Transposes the matrix in place without making a copy. Applicable only to square
	+++: matrices.
	transpose!:	% -> %;
	if R has DifferentialRing then {
		+++: wronskian([$v_1,…,v_n$]) returns the square matrix
		+++:
		+++: $$
		+++: \pmatrix{
		+++: v_1  & … & v_n  \cr
		+++: v_1' & … & v_n' \cr
		+++: \vdots &        & \vdots \cr
		+++: v_1^{(n-1)} & … & v_n^{(n-1)} \cr
		+++: }
		+++: $$
		+++:
		+++: {$v_i$} denotes entries of a vector.
		wronskian: V R -> %;
}
	+++: Returns an $n$ by $m$ zero matrix.
	+++:
	+++: See one, one?.
	zero:           (I, I) -> %;
	+++: Fills the matrix with zeros in place.
	zero!:		% -> ();
	+++: Tests whether every entry is zero.
	zero?:		% -> Boolean;

#if NOMOREBLOODYCOMPILERBUGS
	default {
	commutative?:Boolean	== false;
	copy:% -> %		== map((r:R):R +-> r);
	-: % -> %		== map((r:R):R +-> -r);
	minus!: % -> %		== map!((r:R):R +-> -r);
	map(f:R -> R):% -> %	== (a:%):% +-> map!(f)(copy a);
	colSwap!(a:%,i:I,j:I):%	== colSwap!(a,i,j,1,numberOfRows a);
	rowSwap!(a:%,i:I,j:I):%	== rowSwap!(a,i,j,1,numberOfColumns a);
	numberOfRows(a:%):I	== { (r,c) := dimensions a; r; }
	numberOfColumns(a:%):I	== { (r,c) := dimensions a; c; }
	tensor(a:%, b:%):%	== transpose [tensorGen(a, b)];
	(a:%)^(n:I):%		== { import from Integer; a^(n::Integer); }
	one(n:I):%		== { import from R; diagonal(1, n); }
	coerce(r:R):%		== { import from I; diagonal(r, 1); }

	colCombine! (a:%,c1:R,i1:I,c2:R,i2:I) : % ==
		colCombine! (a,c1,i1,c2,i2,1,numberOfRows a);

	colCombine! (a:%,c1:R,i1:I,c2:R,i2:I,j1:I,j2:I) : % ==
		colCombine! (a,(x:R,y:R):R +-> c1*x+c2*y, i1,i2,j1,j2);

	colCombine! (a:%,f:(R,R)->R,i1:I,i2:I) : % ==
		colCombine! (a,f,i1,i2,1,numberOfRows a);

	rowCombine! (a:%,c1:R,i1:I,c2:R,i2:I) : % ==
		rowCombine! (a,c1,i1,c2,i2,1,numberOfColumns a);

	rowCombine! (a:%,c1:R,i1:I,c2:R,i2:I,j1:I,j2:I) : % ==
		rowCombine! (a,(x:R,y:R):R +-> c1*x+c2*y, i1,i2,j1,j2);

	rowCombine! (a:%,f:(R,R)->R,i1:I,i2:I) : % ==
		rowCombine! (a,f,i1,i2,1,numberOfColumns a);

	map(f:R -> R)(v:V R):% == {
		n := #v;
		a := zero(n, n);
		for j in 1..n repeat a(1,j) := v.j;
		for i in 2..n repeat for j in 1..n repeat
			a(i, j) := f a(prev i, j);
		a;
	}

	square?(a:%):Boolean == {
		import from I;
		(n, m) := dimensions a;
		n = m;
	}

	column(a:%, j:I):V R == {
		(n, m) := dimensions a;
		assert(j > 0); assert(j <= m);
		[a(i, j) for i in 1..n];
	}

	row(a:%, i:I):V R == {
		(n, m) := dimensions a;
		assert(i > 0); assert(i <= n);
		[a(i, j) for j in 1..m];
	}

	columns(a:%):Generator V R == generate {
		import from I;
		n := numberOfColumns a;
		for i in 1..n repeat yield column(a, i);
	}

	rows(a:%):Generator V R == generate {
		import from I;
		n := numberOfRows a;
		for i in 1..n repeat yield row(a, i);
	}

	(a:%) ^ (n:Integer):% == {
		assert(n >= 0);
		assert(square? a);
		zero? n => one numberOfRows a;
		one? n => a;
		b := copy a;
		for i in 2..n repeat b := times!(b, a);
		b;
	}

	(c:R) * (a:%):% == {
		zero? c => zero dimensions a;
		one? c => a;
		c = -1 => -a;
		map((r:R):R +-> c * r)(a);
	}

	times!(c:R, a:%):% == {
		zero? c => map!((r:R):R +-> 0)(a);
		one? c => a;
		c = -1 => minus! a;
		map((r:R):R +-> c * r)(a);
	}

	companion (l:V R, a:R == 1):% == {
		import from I, R;
		n := #l;
		assert(n>0);
		o := zero(n,n);
		for i in 1..prev n repeat {
			o(i,n) := l.i;
			o(next i, i) := a;
		}
		o(n, n) := l.n;
		o;
	}

	diagonal (a:R, n:I): % == {
		assert(n>0);
		o := zero(n,n);
		for i in 1..n repeat o(i,i) := a;
		o;
	}

	diagonal (l:V R): % == {
		import from I;
		n := #l;
		assert(n>0);
		o := zero(n,n);
		for i in 1..n repeat o(i,i) := l.i;
		o;
	}

	diagonal?(a:%) : Boolean == {
		import from I, R;
		(n,m) := dimensions a;
		n ~= m => false;
		for i in 1..n repeat {
			for j in 1..m | i ~= j repeat
				~zero?(a(i,j)) => return false;
		}
		true;
	}

	scalar?(a:%):Boolean == {
		import from I, R;
		(n,m) := dimensions a;
		n ~= m => false;
		zero? n => true;
		p := a(1,1);
		for i in 1..n repeat {
			i > 1 and a(i,i) ~= p => return false;
			for j in 1..m | i ~= j repeat
				~zero?(a(i,j)) => return false;
		}
		true;
	}

	one?(a:%):Boolean == {
		import from I, R;
		(r, c) := dimensions a;
		r > 0 and c > 0 and one?(a(1, 1)) and scalar? a;
	}

	extree (a:%) : ExpressionTree == {
		import from I, R, V R, List ExpressionTree;
		(r, c) := dimensions a;
		l := [extree r, extree c];
		for v in rows a repeat l := append!(l, [extree x for x in v]);
		ExpressionTreeMatrix l;	
	}

	local tensorGen(a:%, b:%):Generator V R == generate {
		import from V R;
		for u in rows a repeat for v in rows b repeat yield tensor(u,v);
	}

	if R has DifferentialRing then {
		wronskian(v:V R):% == {
			import from R;
			map(differentiate) v;
		}
	}

	if R has Ring then {
		random():% == {
			import from I;
			random(1+random()$I mod 100, 1+random()$I mod 100);
		}
	}
	}
#endif
}


+++: Provides tools for lifting maps $R → S$ to maps
+++: ${MR} → {MS}$.
MatrixCategory2(R:Join(ExpressionType, ArithmeticType), MR:MatrixCategory R,
	S:Join(ExpressionType, ArithmeticType), MS:MatrixCategory S): with {
		+++: map(f)(m) returns a matrix whose $\sth{(i,j)}$ entry is $f(m_{ij})$, while
		+++: map(f) returns the mapping $m \to f(m)$.
		+++:
		+++: $f$ denotes a map. $m$ denotes a matrix with entries in R.
		map: (R -> S) -> MR -> MS;
} == add {
	map(f:R -> S)(m:MR):MS == {
		import from MachineInteger;
		(r, c) := dimensions m;
		mm:MS := zero(r, c);
		for i in 1..r repeat for j in 1..r repeat mm(i,j) := f m(i, j);
		mm;
	}
}
