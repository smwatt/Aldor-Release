---- linear-storage.as: Private fixed-extent builder storage experiment.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

-- Not a public Vector/Matrix or final builder interface. The owning constructor
-- supplies private publication/read callbacks and never exposes writable storage.
-- No mathematical membership, bounds origin, tag or DataType policy is selected.
#include "aldorstd"

LinearStorageBuilder(
    T: Type, V: Type, n: Nat,
    publish: Array T -> V,
    readStorage: V -> Array T
): BuilderType(V) with {
    new: () -> %;
    new: T -> %;
    fromValue: V -> %;
    elt: (%, Nat) -> T;
    set!: (%, Nat, T) -> ();
} == add {
    A == Array T;
    Marks == Array Bool;
    Cell == Partial A;
    Rep == Record(storage: Cell, marks: Marks, pending: Nat);
    import from Rep, A, Marks, Cell, Nat, Index, Bool;

    new(): % == per [undefined$Cell, new(0)$Marks, n];
    clear!(b: %): () == {
        rep(b).storage := undefined$Cell;
        rep(b).marks := new(0)$Marks;
        rep(b).pending := n;
    }
    local ensure!(b: %): () == {
        if not defined?(rep(b).storage) then {
            a := new(n)$A;
            freshMarks := new(n)$Marks;
            i: Nat := 0;
            while i < n repeat {
                set!(freshMarks, coerce(i)$Index, false);
                i := i + 1;
            }
            rep(b).storage := coerce(a)$Cell;
            rep(b).marks := freshMarks;
        }
    }
    set!(b: %, i: Nat, x: T): () == {
        i >= n => error "Linear storage: index outside extent";
        ensure! b;
        set!(retract(rep(b).storage)$Cell, coerce(i)$Index, x);
        if not elt(rep(b).marks, coerce(i)$Index) then {
            set!(rep(b).marks, coerce(i)$Index, true);
            rep(b).pending := rep(b).pending - 1;
        }
    }
    elt(b: %, i: Nat): T == {
        i >= n => error "Linear storage: index outside extent";
        not defined?(rep(b).storage) => error "Linear storage: uninitialized entry";
        not elt(rep(b).marks, coerce(i)$Index) => error "Linear storage: uninitialized entry";
        elt(retract(rep(b).storage)$Cell, coerce(i)$Index);
    }
    new(x: T): % == {
        b := new()$%;
        i: Nat := 0;
        while i < n repeat { set!(b, i, x); i := i + 1; }
        b;
    }
    fromValue(v: V): % == {
        source := readStorage v;
        length(source) ~= n => error "Linear storage: wrong source extent";
        b := new()$%;
        i: Nat := 0;
        while i < n repeat {
            set!(b, i, elt(source, coerce(i)$Index));
            i := i + 1;
        }
        b;
    }
    build!(b: %): V == {
        rep(b).pending ~= 0 => error "Linear storage: incomplete value";
        a: A := if n = 0 then new(0)$A else retract(rep(b).storage)$Cell;
        value := publish a;
        clear! b;
        value;
    }
}
