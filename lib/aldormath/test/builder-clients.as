---- builder-clients.as: Separate clients of the two polynomial builder contracts.
#include "aldormath"
#library PolynomialTypes "polynomial-type.ao"
import from PolynomialTypes,Natural;

DenseCoefficientClient(
    R: Ring, P: UnivariatePolynomialType(R, Natural),
    B: UnivariatePolynomialBuilderType(R, P)
): with {
    publishThenReuse!: (B, Natural, R) -> (P, P);
} == add {
    import from B;
    publishThenReuse!(b: B, k: Natural, c: R): (P, P) == {
        setCoeff!(b, k, c);
        first := build! b;
        addCoeff!(b, k, c);
        second := build! b;
        (first, second);
    }
}

SparseCoefficientClient(
    R: Ring, E: Join(TotallyOrderedType, AbelianMonoid, Lattice),
    P: UnivariatePolynomialType(R, E),
    B: SparseUnivariatePolynomialBuilderType(R, E, P)
): with {
    publishThenReuse!: (B, E, R) -> (P, P);
} == add {
    import from B;
    publishThenReuse!(b: B, k: E, c: R): (P, P) == {
        setCoeff!(b, k, c);
        first := build! b;
        addCoeff!(b, k, c);
        second := build! b;
        (first, second);
    }
}
