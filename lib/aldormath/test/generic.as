---- generic.as: Separately compiled clients of the production Math hierarchy.
#include "aldormath"

EuclideanClient(R: EuclideanDomain): with {
    bezout?: (R, R) -> Bool;
} == add {
    import from R;
    bezout?(a: R, b: R): Bool == {
        (g, u, v) := gcdex(a, b);
        g = gcd(a, b) and u * a + v * b = g;
    }
}

AbelianMonoidClient(M: AbelianMonoid): with {
    sum: Tuple M -> M;
} == add {
    import from M;
    sum(xs: Tuple M): M == (+) xs;
}

MonoidClient(M: Monoid): with {
    product: Tuple M -> M;
} == add {
    import from M;
    product(xs: Tuple M): M == (*) xs;
}

ModuleClient(R: Ring, T: Module R, B: ModuleBuilder(R, T)): with {
    combine!: (B, R, T) -> T;
} == add {
    import from B;
    combine!(b: B, r: R, x: T): T == {
        addMultiple!(b, r, x);
        build! b;
    }
}
