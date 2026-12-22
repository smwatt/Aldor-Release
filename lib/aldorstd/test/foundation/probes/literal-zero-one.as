#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
D: DataType with { integer:Literal->%; zero: () -> %; one: () -> %; +: (%,%) -> %; equal?: (%,%) -> Boolean; } == add {
 Rep == Int128$MachineNew;
 import {Int128__Zero: () -> Rep; Int128__One: () -> Rep; Int128__Add: (Rep,Rep) -> Rep; Int128__EQ: (Rep,Rep) -> Bits1$MachineNew;} from Builtin;
 zero():% == per Int128__Zero(); one():% == per Int128__One();
 (x:%)+(y:%):% == per Int128__Add(rep x,rep y);
 equal?(x:%,y:%):Boolean == Int128__EQ(rep x,rep y) pretend Boolean;
integer(l:Literal):%=={import from String;per(if string(l)$String="0" then Int128__Zero()else Int128__One());}
}
import from D;x:D:=0;y:D:=1;verifyProbe(equal?(x,zero()));verifyProbe(equal?(y,one()));print<<"PASS literal"<<newline;
