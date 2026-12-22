#pile
-- Source-level calls to extended checked BCalls preserve value-first results.
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro B1 == Bits1$Machine
import { Int32__AddChk: (B32, B32) -> (B32, B1); } from Builtin;
checkedValid(a: B32, b: B32): (B32, B1) == Int32__AddChk(a, b);
checkedOverflow(a: B32, b: B32): (B32, B1) == Int32__AddChk(a, b);
