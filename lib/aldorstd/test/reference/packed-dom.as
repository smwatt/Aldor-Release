-- Intended packed protocol, with an explicit primitive RawType (not an alias
-- exported as Type). The packed signature itself must preserve both words.
#include "axllib"
#library Support "scalar-support.ao"
import from Support;
macro R == Int128$MachineNew;
Wide: with {
 RawType: % -> R; raw: % -> R; box: R -> %;
 make: () ->* %; valid?: % ->* Boolean;
} == add {
 Rep == R;
 import { Int128__MinVal: () -> R; Int128__One: () -> R;
          Int128__Add: (R,R) -> R; Int128__EQ: (R,R) -> Bits1$MachineNew; } from Builtin;
 RawType(x:%):R == rep x;
 raw(x:%):R == rep x;
 box(x:R):% == per x;
 make():* % == per Int128__Add(Int128__MinVal(),Int128__One());
 valid?(x:%):* Boolean == Int128__EQ(rep x,Int128__Add(Int128__MinVal(),Int128__One())) pretend Boolean;
}
import from Wide;
x:Wide := make();
ok:Boolean := valid?(x);
if not ok then error "packed domain lost high word";
print << "PASS packed domain: both words preserved" << newline;
