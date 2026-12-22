#pile
#assert AssertConfig
#assert LibraryAxlLib
#assert LibraryFoamLib
#include "foamlib.as"
macro B32 == Bits32$Machine
macro F32 == Flo32$Machine
macro BX == Box$Machine
import from Machine
import { Bits32__Zero: () -> B32; BoxBits32: (B32) -> BX;
         UnboxFlo32: (BX) -> F32 } from Builtin
trigger(): F32 == UnboxFlo32(BoxBits32(Bits32__Zero()))
trigger()
