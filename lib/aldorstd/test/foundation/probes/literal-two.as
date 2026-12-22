#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
D:DataType with{integer:Literal->%;equal?:(%,%)->Boolean;}==add{
Rep==Int128$MachineNew;
import{Int128__One:()->Rep;Int128__Add:(Rep,Rep)->Rep;Int128__EQ:(Rep,Rep)->Bits1$MachineNew;}from Builtin;
integer(l:Literal):%==per Int128__Add(Int128__One(),Int128__One());
equal?(x:%,y:%):Boolean==Int128__EQ(rep x,rep y) pretend Boolean;
}
import from D;x:D:=2;verifyProbe(equal?(x,x));print<<"PASS literal two"<<newline;
