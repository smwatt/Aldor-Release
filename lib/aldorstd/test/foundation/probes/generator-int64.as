#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
define Plus: Category == with { +: (%,%) -> %; }
D: DataType with { zero: () -> %; one: () -> %; +: (%,%) -> %; equal?: (%,%) -> Boolean; } == add {
 Rep == Int64$MachineNew;
 import {Int64__Zero: () -> Rep; Int64__One: () -> Rep; Int64__Add: (Rep,Rep) -> Rep; Int64__EQ: (Rep,Rep) -> Bits1$MachineNew;} from Builtin;
 zero():% == per Int64__Zero(); one():% == per Int64__One();
 (x:%)+(y:%):% == per Int64__Add(rep x,rep y);
 equal?(x:%,y:%):Boolean == Int64__EQ(rep x,rep y) pretend Boolean;
}
import from D;
g:Generator D==generate {yield one(); yield one()+one();}
for x in g repeat verifyProbe(equal?(x,one()) or equal?(x,one()+one()));
print<<"PASS generator"<<newline;
