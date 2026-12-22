#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B64 == Bits64$Machine
macro BX == Box$Machine
import { Bits64__Ones: () -> B64; Box32Bits64: (B64) -> BX; } from Builtin
-- K=32 cannot contain this 64-bit pattern; every backend must reject it.
rejected: BX := Box32Bits64(Bits64__Ones())
