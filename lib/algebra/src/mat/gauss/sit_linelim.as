--------------------------- sit_linelim.as ----------------------------------
-- Copyright (c) Thom Mulders 1996
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it ©INRIA 1999, dans sa version 0.1.12
-- Copyright (c) Swiss Federal Polytechnic Institute Zurich, 1996
-----------------------------------------------------------------------------

#include "algebra"

macro {
	I == MachineInteger;
	ARR == PrimitiveArray;
}


-- Historical documentation: LinearEliminationCategory: Thom Mulders; 8 July 96; created.
+++: LinearEliminationCategory is a common category for linear elimination computations.
+++: The category provides operations for computing a row echelon form (REF) of a matrix
+++: and the first dependence relation among vectors.
+++:
+++: Z denotes MachineInteger; ARR denotes PrimitiveArray; V denotes Vector R.
+++:
+++: Arguments: $R$: a coefficient ring; $M$: a matrix type over R.
define LinearEliminationCategory(R:CommutativeRing, M:MatrixCategory R):
	Category == with {
	if R has IntegralDomain then {
		+++: (a,p,r,st) must be the representation of a REF computed by rowEchelon,
		+++: extendedRowEchelon or their bang-versions. When d is returned then for
		+++: $st(i)<j<st(i+1)$ we have that $d(i)$ times the $j$-th column of the REF
		+++: is a linear combination of the first $i$ leading columns of the REF. (The
		+++: $i$-th column is called leading if $i$ is a stair)
		+++:
		+++: $a$ denotes a matrix in REF form. $p$ denotes a permutation of the rows of
		+++: a. $r$ denotes the number of stairs of the REF. ${st}$ denotes the stairs of
		+++: the REF.
		denominators: (M,I->I,I,ARR I) -> ARR R;
		+++: dependence(gen,n) computes the first dependence among the vectors generated. First
		+++: means that dependence(gen,n) stops as soon as a dependence relation exists among
		+++: the vectors generated so far. dependence(gen,n) returns a matrix a, a permutation
		+++: p, the length r of a relation and the maximal denominator d needed for a
		+++: dependence relation. After applying p to the rows of a one gets a matrix whose
		+++: first $r-1$ columns form an upper-triangular matrix. $d$ times the last
		+++: column of $a$ is a linear combination of the first $r-1$ columns of $a$.
		+++: A dependence relation between the columns of $a$ is also a dependence relation
		+++: between the vectors generated.
		+++:
		+++: ${gen}$ denotes a generator of vectors. $n$ denotes the dimension of the
		+++: vectors generated.
		dependence: (Generator Vector R,I) -> (M,I -> I,I,R);
		+++: (a,p,r,d) must be the representation of a REF computed by rowEchelon,
		+++: extendedRowEchelon or their bang-versions. The determinant of the original matrix
		+++: is returned.
		+++:
		+++: $a$ denotes a matrix in REF form. $p$ denotes a permutation of the rows of
		+++: a. $r$ denotes the number of stairs of the REF. $d$ denotes the sign of p.
		deter: (M,I->I,I,I) -> R;
		+++: Returns the determinant of $a$.
		determinant: M -> R;
		+++: Returns the determinant of $a$. Computes in place without copying the input,
		+++: modifying its entries.
		determinant!: M -> R;
	}
	+++: Returns $(c,p,r,st,d,w)$ describing a REF of $a$ and its transformation
	+++: matrix. A row echelon form (REF) has rank $r$ and stairs $j_1<\cdots<j_r$
	+++: such that $b(i,j_i)≠0$, $b(i,j)=0$ for $j<j_i$, and $b(i,j)=0$ for
	+++: $i>r$. It is a REF of $a$ when $u a=b$ for a nonsingular $u$.
	+++:
	+++: The permutation $p$ locates the rows: the REF entry $(i,j)$ is stored at
	+++: $(p(i),j)$ for $j≥ j_i$; other entries may have arbitrary values. The
	+++: array $st$ contains the stairs, with $st(i)=m+1$ for $i>r$, where
	+++: $m$ is the number of columns. The value $d$ is the sign of $p$. The REF
	+++: is stored in $c$, and $u(i,j)$ is stored at $w(p(i),j)$.
	+++:
	+++: See extendedRowEchelonForm.
	extendedRowEchelon: M -> (M,I->I,I,ARR I,I,M);
	+++: Returns $(p,r,st,d,w)$ describing a REF computed in place in $a$, without
	+++: making a copy. A row echelon form (REF) has rank $r$ and stairs
	+++: $j_1<\cdots<j_r$ such that $b(i,j_i)≠0$, $b(i,j)=0$ for $j<j_i$, and
	+++: $b(i,j)=0$ for $i>r$. It is a REF of $a$ when $u a=b$ for a
	+++: nonsingular $u$.
	+++:
	+++: The permutation $p$ locates the rows: the REF entry $(i,j)$ is stored at
	+++: $(p(i),j)$ for $j≥ j_i$; other entries may have arbitrary values. The
	+++: array $st$ contains the stairs, with $st(i)=m+1$ for $i>r$, where
	+++: $m$ is the number of columns. The value $d$ is the sign of $p$. The REF
	+++: is stored in $a$, and $u(i,j)$ is stored at $w(p(i),j)$.
	extendedRowEchelon!: M -> (I->I,I,ARR I,I,M);
	+++: We say that a matrix $a$ is in REF if there are $r$ (the rank) and
	+++: $j_1<j_2<\cdots<j_r$ (the stairs) such that $a(i,j_i)≠ 0$, $a(i,j)=0$
	+++: for $j<j_i$ and $a(i,j)=0$ for $i>r$.
	+++:
	+++: We say that a matrix $b$ is a REF of the matrix $a$ if $b$ is in REF and
	+++: there exists a non-singular matrix $u$ such that $ua=b$.
	+++:
	+++: Returns a REF b of a and the transformation matrix u such that $ua=b$.
	+++:
	+++: See extendedRowEchelon.
	+++:
	+++: $a$ denotes a matrix whose REF has to be computed.
	extendedRowEchelonForm: M -> (M,M);
	+++: Returns $([r_1,…,r_r],[c_1,…,c_r])$, where $r$ is the rank and the
	+++: submatrix at the intersections of these rows and columns is invertible.
	+++:
	+++: See rank, span.
	maxInvertibleSubmatrix: M -> (Array I, Array I);
	+++: Returns row and column indices of an invertible submatrix of size equal to the
	+++: rank. Computes in place without copying the input, modifying its entries.
	maxInvertibleSubmatrix!: M -> (Array I, Array I);
	+++: Z denotes MachineInteger.
	+++:
	+++: Returns the row index of an appropriate pivot for column $c$ at row $r$ or
	+++: below. The matrix considered is $a$ with its rows permuted by $p$.
	+++:
	+++: Arguments: $p$: a permutation; $c$: a column index; $r$: a row index.
	pivot: (M, I -> I, I, I) -> I;
	if R has IntegralDomain then {
		+++: Returns the rank of $a$.
		+++:
		+++: See span.
		rank: M -> I;
		+++: Returns the rank of $a$. Computes in place without copying the input, modifying
		+++: its entries.
		rank!: M -> I;
	}
	+++: Returns $(c,p,r,st,d)$ describing a REF of $a$. A row echelon form (REF) has
	+++: rank $r$ and stairs $j_1<\cdots<j_r$ such that $b(i,j_i)≠0$,
	+++: $b(i,j)=0$ for $j<j_i$, and $b(i,j)=0$ for $i>r$. It is a REF of $a$
	+++: when $u a=b$ for a nonsingular $u$.
	+++:
	+++: The permutation $p$ locates the rows: the REF entry $(i,j)$ is stored at
	+++: $(p(i),j)$ for $j≥ j_i$; other entries may have arbitrary values. The
	+++: array $st$ contains the stairs, with $st(i)=m+1$ for $i>r$, where
	+++: $m$ is the number of columns. The value $d$ is the sign of $p$. The REF
	+++: is stored in $c$.
	+++:
	+++: See rowEchelonForm.
	rowEchelon: M -> (M,I->I,I,ARR I,I);
	+++: Returns $(p,r,st,d)$ describing a REF computed in place in $a$, without
	+++: making a copy. A row echelon form (REF) has rank $r$ and stairs
	+++: $j_1<\cdots<j_r$ such that $b(i,j_i)≠0$, $b(i,j)=0$ for $j<j_i$, and
	+++: $b(i,j)=0$ for $i>r$. It is a REF of $a$ when $u a=b$ for a
	+++: nonsingular $u$.
	+++:
	+++: The permutation $p$ locates the rows: the REF entry $(i,j)$ is stored at
	+++: $(p(i),j)$ for $j≥ j_i$; other entries may have arbitrary values. The
	+++: array $st$ contains the stairs, with $st(i)=m+1$ for $i>r$, where
	+++: $m$ is the number of columns. The value $d$ is the sign of $p$. The REF
	+++: is stored in $a$.
	rowEchelon!: M -> (I->I,I,ARR I,I);
	+++: Computes a REF in place in $a$ and applies the same elementary transformations
	+++: to $b$ in place. Returns $(p,r,st,d)$ with the same permutation, rank,
	+++: stair-array and sign conventions as the one-matrix form of rowEchelon!.
	rowEchelon!: (M, M) -> (I->I,I,ARR I,I);
	+++: We say that a matrix $a$ is in REF if there are $r$ (the rank) and
	+++: $j_1<j_2<\cdots<j_r$ (the stairs) such that $a(i,j_i)≠ 0$, $a(i,j)=0$
	+++: for $j<j_i$ and $a(i,j)=0$ for $i>r$.
	+++:
	+++: We say that a matrix $b$ is a REF of the matrix $a$ if $b$ is in REF and
	+++: there exists a non-singular matrix $u$ such that $ua=b$.
	+++:
	+++: Returns a REF of a.
	+++:
	+++: See rowEchelon!.
	+++:
	+++: $a$ denotes a matrix whose REF has to be computed.
	rowEchelonForm: M -> M;
	+++: Returns $[c_1,…,c_r]$, where $r$ is the rank and columns
	+++: $c_1,…,c_r$ generate the span of $a$.
	+++:
	+++: See maxInvertibleSubmatrix, rank.
	span: M -> Array I;
	+++: Returns indices of columns forming a basis for the span of $a$. Computes in
	+++: place without copying the input, modifying its entries.
	span!: M -> Array I;
	default {
		span(a:M):Array I == span! copy a;

		if R has IntegralDomain then {
			determinant(a:M):R	== determinant! copy a;
			rank(a:M):I		== rank! copy a;

			rank!(a:M):I == {
			-- TEMPORARY: BLOODY 1.1.12p4 COMPILER BUG OTHERWISE
				-- (p,r,st,d) := rowEchelon!(a);
				(p,r,st,d) := rowEchelon!(a,
						zero(numberOfRows a, 0$I));
				r;
			}

			determinant!(a:M):R == {
			-- TEMPORARY: BLOODY 1.1.12p4 COMPILER BUG OTHERWISE
				-- (p,r,st,d) := rowEchelon!(a);
				(p,r,st,d) := rowEchelon!(a,
						zero(numberOfRows a, 0$I));
				deter(a,p,r,d);
			}
		}

		span!(a:M):Array I == {
			import from I, ARR I;
			-- TEMPORARY: BLOODY 1.1.12p4 COMPILER BUG OTHERWISE
			-- (p,r,st,d) := rowEchelon!(a);
			(p,r,st,d) := rowEchelon!(a, zero(numberOfRows a, 0$I));
			[st i for i in 1..r];
		}

		maxInvertibleSubmatrix!(a:M):(Array I, Array I) == {
			import from I, ARR I;
			-- TEMPORARY: BLOODY 1.1.12p4 COMPILER BUG OTHERWISE
			-- (p,r,st,d) := rowEchelon!(a);
			(p,r,st,d) := rowEchelon!(a, zero(numberOfRows a, 0$I));
			([p i for i in 1..r], [st i for i in 1..r]);
		}

		maxInvertibleSubmatrix(a:M):(Array I, Array I) ==
			maxInvertibleSubmatrix! copy a;


		rowEchelon!(a:M):(I->I,I,ARR I,I) ==
			rowEchelon!(a, zero(numberOfRows a, 0));

		rowEchelon(a:M): (M,I->I,I,ARR I,I) == {
			copya := copy a;
			-- TEMPORARY: BLOODY 1.1.12p4 COMPILER BUG OTHERWISE
			-- (p,r,st,d) := rowEchelon!(copya);
			(p,r,st,d) :=
				rowEchelon!(copya,zero(numberOfRows copya,0$I));
			(copya,p,r,st,d);
		}

		rowEchelonForm(a:M):M == {
			import from I, ARR I;
			(b,p,r,st,d) := rowEchelon(a);
			(n, m) := dimensions b;
			c := zero(n,m);
			for i in 1..n repeat {
				for j in st(i)..m repeat c(i,j) := b(p(i),j);
			}
			c;
		}

		extendedRowEchelon(a:M): (M,I->I,I,ARR I,I,M) == {
			copya := copy a;
			(p,r,st,d,t) := extendedRowEchelon!(copya);
			(copya,p,r,st,d,t);
		}

		extendedRowEchelon!(a:M): (I->I,I,ARR I,I,M) == {
			b := one numberOfRows a;
			(p,r,st,d) := rowEchelon!(a, b);
			(p,r,st,d,b);
		}

		extendedRowEchelonForm(a:M): (M,M) == {
			import from I, ARR I;
			(b,p,r,st,d,t) := extendedRowEchelon(a);
			(n, m) := dimensions b;
			c := zero(n,m);
			u := zero(n,n);
			for i in 1..n repeat {
				for j in st(i)..m repeat c(i,j) := b(p(i),j);
				for j in 1..n repeat u(i,j) := t(p(i),j);
			}
			(c, u);
		}

		pivot(a:M, p:I->I, c:I, r:I):I == {
			import from Boolean, R;
			n := numberOfRows a;
			l := r;
			while (l <= n and zero? a(p l, c)) repeat l := next l;
			l > n => l;
			sz := relativeSize a(p l, c);
			for ll in next(l)..n repeat {
				if (~zero?(x := a(p ll, c))) and
					((s := relativeSize x) < sz) then {
						l := ll;
						sz := s;
				}
			}
			l;
		}
	}
}

