---- matrix-values.as: Immutable dense Ring matrices with explicit closed bounds.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"
#library VectorValues "vector-values.ao"
#library MatrixTypes "matrix-type.ao"
import from VectorValues, MatrixTypes;

local DenseMatrixBuilder(
    R: Ring, rows: ClosedRange, columns: ClosedRange,
    M: MatrixType(rows,columns,R),
    publish: Array R -> M, copyValue: M -> Array R,
    zeroStorage: () -> Array R, position: (Int, Int) -> Index
): MatrixBuilderType(R, M) == add {
    A == Array R;
    Cell == Partial A;
    Rep == Record(storage: Cell);
    import from Rep, Cell, A, R, Nat, Index, Natural, ClosedRange;
    local size: Nat == toNat(length(rows) * length(columns))$Natural;
    new(): % == per [undefined$Cell];
    new(c: R): % == {
        a := new(size)$A;
        k: Nat := 0;
        while k < size repeat {
            set!(a,coerce(k)$Index,c);
            k := k + 1;
        }
        per [coerce(a)$Cell];
    }
    new(p: M): % == per [coerce(copyValue p)$Cell];
    clear!(b: %): () == { rep(b).storage := undefined$Cell; }
    local storage!(b: %): A == {
        if not defined?(rep(b).storage) then rep(b).storage := coerce(zeroStorage())$Cell;
        retract(rep(b).storage)$Cell;
    }
    elt(b: %, i: Int, j: Int): R == {
        k := position(i,j);
        not defined?(rep(b).storage) => 0;
        elt(retract(rep(b).storage)$Cell,k);
    }
    set!(b: %, i: Int, j: Int, c: R): () == {
        k := position(i,j);
        set!(storage! b,k,c);
    }
    addElt!(b: %, i: Int, j: Int, c: R): () == set!(b,i,j,elt(b,i,j)+c);
    add!(b: %, p: M): () == {
        if size ~= 0 then for i in rows repeat for j in columns repeat
            addElt!(b,i,j,elt(p,i,j)$M);
    }
    sub!(b: %, p: M): () == {
        if size ~= 0 then for i in rows repeat for j in columns repeat
            addElt!(b,i,j,-(elt(p,i,j)$M));
    }
    addMultiple!(b: %, c: R, p: M): () == {
        if size ~= 0 then for i in rows repeat for j in columns repeat
            addElt!(b,i,j,c * (elt(p,i,j)$M));
    }
    build!(b: %): M == {
        a := storage! b;
        value := publish a;
        clear! b;
        value;
    }
}

Matrix(rows: ClosedRange, columns: ClosedRange, R: Ring):
    MatrixType(rows, columns, R) with {
    Builder: MatrixBuilderType(R, %);
} == add {
    Rep == Array R;
    P == %;
    import from Rep, R, Int, Nat, Integer, Natural, Index, ClosedRange;

    -- The exact product is checked before conversion or allocation. Empty
    -- rectangles need no conversion of their potentially huge other extent.
    local exactSize: Natural == length(rows) * length(columns);
    local size: Nat == toNat(exactSize)$Natural;
    local width: Nat == if size = 0 then 0 else toNat(length columns)$Natural;
    local offset(bounds: ClosedRange, i: Int): Nat == {
        not contains?(bounds, i) => error "Matrix: index outside bounds";
        toNat(coerce(i)$Integer - coerce(low bounds)$Integer)$Integer;
    }
    local position(i: Int, j: Int): Index == {
        r := offset(rows, i);
        c := offset(columns, j);
        coerce(r * width + c)$Index;
    }
    local publish(a: Rep): P == per a;
    local zeros(): Rep == {
        a := new(size)$Rep;
        k: Nat := 0;
        while k < size repeat { set!(a, coerce(k)$Index, 0$R); k := k + 1; }
        a;
    }
    local copy(p: P): Rep == {
        a := new(size)$Rep;
        k: Nat := 0;
        while k < size repeat {
            i := coerce(k)$Index;
            set!(a, i, elt(rep p, i));
            k := k + 1;
        }
        a;
    }
    matrix(f: (Int, Int) -> R): % == {
        a := new(size)$Rep;
        if size ~= 0 then for i in rows repeat for j in columns repeat
            set!(a, position(i,j), f(i,j));
        per a;
    }
    elt(p: %, i: Int, j: Int): R == elt(rep p, position(i,j));
    0: % == per zeros();
    (p: %) = (q: %): Bool == {
        k: Nat := 0;
        while k < size repeat {
            i := coerce(k)$Index;
            if elt(rep p,i) ~= elt(rep q,i) then return false;
            k := k + 1;
        }
        true;
    }
    (p: %) + (q: %): % == matrix((i:Int,j:Int):R +-> elt(p,i,j) + elt(q,i,j));
    -(p: %): % == matrix((i:Int,j:Int):R +-> -elt(p,i,j));
    (p: %) - (q: %): % == p + (-q);
    (c: R) * (p: %): % == matrix((i:Int,j:Int):R +-> c * elt(p,i,j));
    (p: %) * (c: R): % == matrix((i:Int,j:Int):R +-> elt(p,i,j) * c);
    local dot(inner: ClosedRange, left: Int -> R, right: Int -> R): R == {
        s:R := 0;
        for k in inner repeat s := s + left(k) * right(k);
        s;
    }
    local multiply(left: (Int,Int)->R, right: (Int,Int)->R,
                   inner: ClosedRange): P == matrix((i:Int,j:Int):R +->
        dot(inner, (k:Int):R +-> left(i,k),
                   (k:Int):R +-> right(k,j)))$P;
    (v: Vector(rows,R)) * (p: %): Vector(columns,R) ==
        vector((j:Int):R +-> dot(rows,
            (i:Int):R +-> elt(v,i)$Vector(rows,R),
            (i:Int):R +-> elt(p,i,j)))$Vector(columns,R);
    (p: %) * (v: Vector(columns,R)): Vector(rows,R) ==
        vector((i:Int):R +-> dot(columns,
            (j:Int):R +-> elt(p,i,j),
            (j:Int):R +-> elt(v,j)$Vector(columns,R)))$Vector(rows,R);
    prod(inner: ClosedRange, M1: MatrixType(rows,inner,R),
         M2: MatrixType(inner,columns,R)): (M1,M2) -> % == {
        (p:M1,q:M2):P +-> multiply(
            (i:Int,j:Int):R +-> elt(p,i,j)$M1,
            (i:Int,j:Int):R +-> elt(q,i,j)$M2, inner);
    }
    transpose(Source: MatrixType(columns,rows,R)): Source -> % ==
        (p:Source):P +-> matrix((i:Int,j:Int):R +-> elt(p,j,i)$Source)$P;
    if rows = columns then {
        1: % == matrix((i:Int,j:Int):R +-> { i = j => 1; 0; });
        (p: %) * (q: %): % == multiply((i:Int,j:Int):R +-> elt(p,i,j),
            (i:Int,j:Int):R +-> elt(q,i,j),columns);
    }

    Builder: MatrixBuilderType(R, P) ==
        DenseMatrixBuilder(R,rows,columns,P,publish,copy,zeros,position);
}
