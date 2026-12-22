-- Frontend recognition is insufficient: literal lowering must use the packed
-- floating result ABI. genLit currently requests the ordinary Word result.
#include "axllib"
#library Support "scalar-support.ao"
import from Support;
macro R == Flo32$MachineNew;
SmallFloat: with {
 RawType: % -> R; raw: % -> R; box: R -> %;
 float: Literal ->* %;
 valid?: % ->* Boolean;
} == add {
 Rep == R;
 import { SFlo1: () -> R; Flo32__EQ: (R,R) -> Bits1$MachineNew; } from Builtin;
 RawType(x:%):R == rep x; raw(x:%):R == rep x; box(x:R):% == per x;
 float(l:Literal):* % == per SFlo1();
 valid?(x:%):* Boolean == Flo32__EQ(rep x,SFlo1()) pretend Boolean;
}
import from SmallFloat;
x:SmallFloat := 2.5;
ok:Boolean:=valid?(x);
if not ok then error "packed floating literal ABI lost";
print << "PASS packed floating literal" << newline;
