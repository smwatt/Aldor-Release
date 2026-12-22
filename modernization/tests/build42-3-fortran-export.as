#include "axllib"
import from SingleInteger, SingleFloat, DoubleFloat;
import from Complex SingleFloat, Complex DoubleFloat;
export {
        ftnSample: SingleInteger -> BSFlo;
        ftnComplex: Complex SingleFloat -> BSFlo;
        ftnDouble: Complex DoubleFloat -> BDFlo;
} to Foreign Fortran;
ftnSample(n: SingleInteger): BSFlo == ((n::SingleFloat) * 2.0)::BSFlo;
ftnComplex(z: Complex SingleFloat): BSFlo == (real z + imag z)::BSFlo;
ftnDouble(z: Complex DoubleFloat): BDFlo == (real z + imag z)::BDFlo;
import { ftnProbe: () -> SingleInteger } from Foreign C;
print << ftnProbe() << newline;
