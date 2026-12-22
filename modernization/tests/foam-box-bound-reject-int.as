#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro I64 == Int64$Machine
macro BX == Box$Machine
import { Int64__MinVal: () -> I64; Box32Int64: (I64) -> BX; } from Builtin
-- Int64's minimum is outside the signed K=32 interval.
rejected: BX := Box32Int64(Int64__MinVal())
