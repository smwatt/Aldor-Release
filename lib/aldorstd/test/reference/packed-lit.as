#include "axllib"
#library Support "scalar-support.ao"
import from Support;
macro R == Int16$MachineNew;
Small: with {
 RawType: % -> R; raw: % -> R; box: R -> %;
 integer: Literal ->* %;
} == add {
 Rep == R;
 import { Int16__One: () -> R; } from Builtin;
 RawType(x:%):R == rep x; raw(x:%):R == rep x; box(x:R):% == per x;
 integer(l:Literal):* % == per Int16__One();
}
import from Small;
x:Small := 42;
import { Int16__One: () -> R; Int16__EQ: (R,R) -> Bits1$MachineNew; } from Builtin;
if not (Int16__EQ(raw(x)$Small,Int16__One()) pretend Boolean) then error "literal result lost";
print << "PASS packed literal recognized" << newline;
