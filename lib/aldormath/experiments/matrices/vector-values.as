---- vector-values.as: Immutable fixed-range ordinary-Type vectors.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"
#library LinearStorage "linear-storage.ao"
import from LinearStorage;

-- Candidate interface name, not exported by the public Math archive.
define VectorBuilderType(T: Type, V: Type): Category == BuilderType(V) with {
    new: () -> %;
    new: T -> %;
    fromValue: V -> %;
    elt: (%, Int) -> T;
    set!: (%, Int, T) -> ();
}

local VectorStorageBuilder(
    T: Type, V: Type, bounds: ClosedRange,
    publish: Array T -> V, storage: V -> Array T
): VectorBuilderType(T,V) == add {
    Rep == LinearStorageBuilder(T,V,toNat(length(bounds)$ClosedRange)$Natural,
                                publish,storage);
    import from Rep, ClosedRange, Nat;
    local position(i: Int): Nat == {
        not contains?(bounds,i) => error "Vector: index outside bounds";
        toNat((coerce(i)$Integer - coerce(low bounds)$Integer)$Integer)$Integer;
    }
    new(): % == per(new()$Rep);
    new(x: T): % == per(new(x)$Rep);
    fromValue(v: V): % == per(fromValue(v)$Rep);
    elt(b: %, i: Int): T == elt(rep b,position i)$Rep;
    set!(b: %, i: Int, x: T): () == set!(rep b,position i,x)$Rep;
    clear!(b: %): () == clear!(rep b)$Rep;
    build!(b: %): V == build!(rep b)$Rep;
}

Vector(bounds: ClosedRange, T: Type): LinearAggregateType(T) with {
    vector: (Int -> T) -> %;
    elt: (%, Int) -> T;
    length: % -> Natural;
    Builder: VectorBuilderType(T,%);
    if T has EqualityType then EqualityType;
    if T has AbelianMonoid then AbelianMonoid;
    if T has CancellationAbelianMonoid then CancellationAbelianMonoid;
    if T has AbelianGroup then AbelianGroup;
    if T has Lattice then Lattice;
    if T has Ring then {
        *: (T, %) -> %;
        *: (%, T) -> %;
    }
} == add {
    Rep == Array T;
    V == %;
    import from Rep, ClosedRange, Int, Nat, Natural, Index;
    local n: Nat == toNat(length bounds)$Natural;
    local position(i: Int): Index == {
        not contains?(bounds,i) => error "Vector: index outside bounds";
        coerce(toNat((coerce(i)$Integer - coerce(low bounds)$Integer)$Integer)$Integer)$Index;
    }
    local publish(a: Rep): V == per a;
    local storage(v: V): Rep == rep v;
    vector(f: Int -> T): % == {
        a := new(n)$Rep;
        for i in bounds repeat set!(a,position i,f i);
        per a;
    }
    elt(v: %, i: Int): T == elt(rep v,position i);
    length(v: %): Natural == length bounds;
    generator(v: %): Generator T == generate {
        for i in bounds repeat yield elt(v,i);
    }
    Builder: VectorBuilderType(T,V) ==
        VectorStorageBuilder(T,V,bounds,publish,storage);

    if T has EqualityType then {
        import from T;
        (v: %) = (w: %): Bool == {
            for i in bounds repeat if elt(v,i) ~= elt(w,i) then return false;
            true;
        }
    }
    if T has AbelianMonoid then {
        import from T;
        0: % == vector((i:Int):T +-> 0);
        (v: %) + (w: %): % == vector((i:Int):T +-> elt(v,i) + elt(w,i));
    }
    if T has CancellationAbelianMonoid then {
        import from T;
        (v: %) - (w: %): Partial % == {
            import from Partial T, Partial V;
            a := new(n)$Rep;
            for i in bounds repeat {
                c: Partial T := (elt(v,i) - elt(w,i))@Partial(T);
                if not defined? c then return undefined$Partial(V);
                set!(a,position i,retract c);
            }
            coerce(per a)$Partial(V);
        }
    }
    if T has AbelianGroup then {
        import from T;
        -(v: %): % == vector((i:Int):T +-> -elt(v,i));
        (v: %) - (w: %): % == v + (-w);
    }
    if T has Lattice then {
        import from T;
        inf(v: %, w: %): % == vector((i:Int):T +-> inf(elt(v,i),elt(w,i))$T);
        sup(v: %, w: %): % == vector((i:Int):T +-> sup(elt(v,i),elt(w,i))$T);
    }
    if T has Ring then {
        import from T;
        (c: T) * (v: %): % == vector((i:Int):T +-> c * elt(v,i));
        (v: %) * (c: T): % == vector((i:Int):T +-> elt(v,i) * c);
    }
}
