---- polynomial-generic.as: Separately compiled frozen polynomial clients.
#include "aldormath"
#library PolynomialTypes "polynomial-type.ao"
import from PolynomialTypes;

PolynomialClient(
    R: Ring,
    E: Join(TotallyOrderedType, AbelianMonoid, Lattice),
    P: UnivariatePolynomialType(R, E)
): with {
    termsAgree?: P -> Bool;
    sorted?: P -> Bool;
} == add {
    import from R, E, P;
    termsAgree?(p: P): Bool == {
        for t in terms p repeat {
            (c, e) := t;
            if zero? c or coeff(p, e) ~= c then return false;
        }
        true;
    }
    sorted?(p: P): Bool == {
        seen?: Bool := false;
        previous: E := 0;
        for t in terms p repeat {
            (c, e) := t;
            if seen? and previous <= e then return false;
            previous := e;
            seen? := true;
        }
        true;
    }
}
