#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
define AS21Plus: Category == with { +: (%,%) -> %; }
D: DataType with { zero: () -> %; one: () -> %; +: (%,%) -> %; equal?: (%,%) -> Boolean; } == add {
 Rep == Int128$MachineNew;
 import {Int128__Zero: () -> Rep; Int128__One: () -> Rep; Int128__Add: (Rep,Rep) -> Rep; Int128__EQ: (Rep,Rep) -> Bits1$MachineNew;} from Builtin;
 zero():% == per Int128__Zero(); one():% == per Int128__One();
 (x:%)+(y:%):% == per Int128__Add(rep x,rep y);
 equal?(x:%,y:%):Boolean == Int128__EQ(rep x,rep y) pretend Boolean;
}
extend D:DataType with AS21Plus == D add { Rep==Int128$MachineNew; };
f(T:DataType with AS21Plus,x:T):T==x+x;
import from D;verifyProbe(equal?(f(D,one()),one()+one()));verifyProbe(D has AS21Plus);print<<"PASS extension"<<newline;
