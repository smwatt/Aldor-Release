#include "aldormath"
-- Immutable 2x2 integer matrices form a genuine noncommutative ring.
TestMatrix: Ring with {
    matrix: (Integer, Integer, Integer, Integer) -> %;
} == add {
    Rep == Record(a: Integer, b: Integer, c: Integer, d: Integer);
    import from Rep, Integer;
    matrix(a: Integer, b: Integer, c: Integer, d: Integer): % == per [a,b,c,d];
    0: % == matrix(0, 0, 0, 0);
    1: % == matrix(1, 0, 0, 1);
    (x: %) = (y: %): Bool == rep(x).a = rep(y).a and
        rep(x).b = rep(y).b and rep(x).c = rep(y).c and rep(x).d = rep(y).d;
    (x: %) + (y: %): % == matrix(rep(x).a + rep(y).a, rep(x).b + rep(y).b,
        rep(x).c + rep(y).c, rep(x).d + rep(y).d);
    -(x: %): % == matrix(-rep(x).a, -rep(x).b, -rep(x).c, -rep(x).d);
    (x: %) - (y: %): % == x + (-y);
    (x: %) * (y: %): % == matrix(
        rep(x).a * rep(y).a + rep(x).b * rep(y).c,
        rep(x).a * rep(y).b + rep(x).b * rep(y).d,
        rep(x).c * rep(y).a + rep(x).d * rep(y).c,
        rep(x).c * rep(y).b + rep(x).d * rep(y).d);
}
