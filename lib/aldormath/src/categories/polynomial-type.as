---- polynomial-type.as: Central univariate polynomial contracts.
----
-------------------------------------------------------------------------------
---- This file is part of Aldor.  Aldor is licensed under the Apache License,
---- version 2.0. See legal/LICENSE in the Aldor distribution for details.
---- Copyright (C) 2026 Stephen M. Watt
-------------------------------------------------------------------------------

#include "aldormath"

define UnivariatePolynomialType(
    R: Ring,
    E: Join(TotallyOrderedType, AbelianMonoid, Lattice)
): Category
== Join(Ring, Bimodule(R, R)) with {
    coerce: R -> %;
    monom: (R, E) -> %;
    coeff: (%, E) -> R;
    degree: % -> E;
    tdegree: % -> E;
        ++: Degree and trailing degree error for the zero polynomial.
    lcoeff: % -> R;
    tcoeff: % -> R;
        ++: Both coefficients are zero for the zero polynomial.
    reductum: % -> %;
        ++: Removes the leading term; reductum(0)=0.
    terms: % -> Generator Cross(R, E);
        ++: Nonzero terms in descending exponent order. The indeterminate is
        ++  central; left and right coefficient actions retain their order.
}

import from Natural;
define UnivariatePolynomialBuilderType(R: Ring, P: UnivariatePolynomialType(R, Natural)):
    Category == ModuleBuilder(R, P) with {
    new: () -> %;
    new: P -> %;
    coeff: (%, Natural) -> R;
    setCoeff!: (%, Natural, R) -> ();
    addCoeff!: (%, Natural, R) -> ();
}
define SparseUnivariatePolynomialBuilderType(
    R: Ring, E: Join(TotallyOrderedType, AbelianMonoid, Lattice),
    P: UnivariatePolynomialType(R, E)
): Category == ModuleBuilder(R, P) with {
    new: () -> %;
    new: P -> %;
    coeff: (%, E) -> R;
    setCoeff!: (%, E, R) -> ();
    addCoeff!: (%, E, R) -> ();
}
