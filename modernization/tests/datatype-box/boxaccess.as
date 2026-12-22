#include "aldorstd"
BoxAccess(T: DataType): with {
    pass: T -> T;
    middle: (T,T,T) -> T;
    obtain: (() -> T) -> T;
    genericRound: T -> T;
    partialRound: T -> T;
} == add {
    pass(x:T):T == x;
    middle(a:T,b:T,c:T):T == b;
    obtain(f:()->T):T == f();
    genericRound(x:T):T == {
        G == Generic(T); import from G;
        retract(coerce(x)@G);
    }
    partialRound(x:T):T == {
        P == Partial(T); import from P;
        v:P := [x];
        if failed? v then error "unexpected Partial failure";
        retract v;
    }
}
