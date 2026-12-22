#include "aldormath"
-- Check the default on a noncommutative monoid without addition.
PowerMatrix: Monoid with {
    matrix: (Integer, Integer, Integer, Integer) -> %;
} == add {
    Rep == Record(a: Integer, b: Integer, c: Integer, d: Integer);
    import from Rep, Integer;
    matrix(a: Integer, b: Integer, c: Integer, d: Integer): % == per [a,b,c,d];
    1: % == matrix(1, 0, 0, 1);
    (x: %) = (y: %): Bool == rep(x).a = rep(y).a and
        rep(x).b = rep(y).b and rep(x).c = rep(y).c and rep(x).d = rep(y).d;
    (x: %) * (y: %): % == matrix(
        rep(x).a * rep(y).a + rep(x).b * rep(y).c,
        rep(x).a * rep(y).b + rep(x).b * rep(y).d,
        rep(x).c * rep(y).a + rep(x).d * rep(y).c,
        rep(x).c * rep(y).b + rep(x).d * rep(y).d);
}

-- The power operation must be visible through the category alone.
naturalPower(M: Monoid, x: M, n: Natural): M == x ^ n;
