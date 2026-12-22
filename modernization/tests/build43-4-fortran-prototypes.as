#include "axllib"
SI ==> SingleInteger;
SF ==> SingleFloat;
DF ==> DoubleFloat;
SC ==> Complex SF;
DC ==> Complex DF;
import from SI, SF, DF, SC, DC, Character, String;
export {
    abiExportInt: () -> SI;
    abiExportSC: () -> SC;
    abiExportDC: () -> DC;
} to Foreign Fortran;
abiExportInt(): SI == 42;
abiExportSC(): SC == complex(1.5, 2.5);
abiExportDC(): DC == complex(2.0, 3.0);
import {
    abiNull: () -> SI;
    abiInt: SI -> SI;
    abiSingle: SF -> SF;
    abiDouble: DF -> DF;
    abiText: (Character, String) -> SI;
    abiChar: () -> Character;
    abiSC: SC -> SC;
    abiDC: DC -> DC;
    abiCallback: (SI -> SI, SI) -> SI;
} from Foreign Fortran;
twice(n: SI): SI == n+n;
check(b: Boolean): () == { if not b then error "Fortran ABI assertion"; }
check(abiNull() = 42);
check(abiInt(21) = 42);
check(abiSingle(1.5) = 3.0);
check(abiDouble(2.5) = 5.0);
check(abiText(char "Q", "abc") = 42);
check(abiChar() = char "Z");
s := abiSC(complex(1.5, 2.5));
d := abiDC(complex(2.0, 3.0));
check(real s = 2.5 and imag s = 3.5);
check(real d = 3.0 and imag d = 4.0);
check(abiCallback(twice, 21) = 42);
print << "FORTRAN ABI PASS" << newline;
