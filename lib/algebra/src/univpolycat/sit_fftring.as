----------------------------- sit_fftring.as --------------------------------
-- Copyright (c) Manuel Bronstein 1998
-- Copyright (c) INRIA 1999, Version 0.1.12
-- Logiciel Sum^it (c) INRIA 1999, dans sa version 0.1.12
-----------------------------------------------------------------------------

#include "algebra"


-- Historical documentation: FFTRing: Manuel Bronstein; 29/7/98; created.
+++: Rings that export an algorithm for the FFT product of univariate polynomials over
+++: themselves.
define FFTRing: Category == CommutativeRing with {
	+++: Returns the product $pq$ computed using FFT.
	+++:
	+++: See fft!.
	+++:
	+++: $P$ denotes a polynomial type.
	fft: (P: UnivariatePolynomialAlgebra0 %) -> (P, P) -> Partial P;
	+++: Replaces $r$ by $r + pq$ where the product is computed using FFT. The space
	+++: occupied by the first argument $r$ is allowed to be reused. Returns true if the
	+++: product could not be computed by the FFT method, false otherwise.
	+++:
	+++: See fft.
	+++:
	+++: $P$ denotes a polynomial type.
	fft!: (P: UnivariatePolynomialAlgebra0 %) -> (P, P, P) -> Boolean;
	+++: Returns $n$ such that the FFT multiplication is used in $R[x]$ for
	+++: polynomials of degree greater than or equal to $n$.
	+++:
	+++: If this constant is $0$, then FFT multiplication is not used at all in
	+++: $R[x]$.
	fftCutoff: MachineInteger;
}

