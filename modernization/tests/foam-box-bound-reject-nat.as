#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro N64 == Nat64$Machine
macro B64 == Bits64$Machine
macro BX == Box$Machine
import { Bits64__Ones: () -> B64; Box32Nat64: (N64) -> BX; } from Builtin
-- UINT64_MAX is outside the unsigned K=32 interval.
rejected: BX := Box32Nat64(Bits64__Ones() pretend N64)
