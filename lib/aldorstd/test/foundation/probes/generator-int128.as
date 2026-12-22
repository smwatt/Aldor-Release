#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
define Plus: Category == with { +: (%,%) -> %; }
D: DataType with { zero: () -> %; one: () -> %; +: (%,%) -> %; equal?: (%,%) -> Boolean; } == add {
 Rep == Int128$MachineNew;
 import {Int128__Zero: () -> Rep; Int128__One: () -> Rep; Int128__Add: (Rep,Rep) -> Rep; Int128__EQ: (Rep,Rep) -> Bits1$MachineNew;} from Builtin;
 zero():% == per Int128__Zero(); one():% == per Int128__One();
 (x:%)+(y:%):% == per Int128__Add(rep x,rep y);
 equal?(x:%,y:%):Boolean == Int128__EQ(rep x,rep y) pretend Boolean;
}
import from D;
g:Generator D==generate {yield one(); yield one()+one();}
for x in g repeat verifyProbe(equal?(x,one()) or equal?(x,one()+one()));
print<<"PASS generator"<<newline;
