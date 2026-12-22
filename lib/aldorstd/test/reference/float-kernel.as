#include "axllib"
#include "scalars.as"
import from SingleInteger,Boolean,String;
checks:SingleInteger:=0;
check(b:Boolean):()=={
 free checks;
 if not b then error "float kernel test";
 checks:=checks+1;
}
rounding128:SingleInteger := 0;
test128(s:String,expectedLow:SingleInteger,expectedHigh:SingleInteger,strict?:Boolean):()== {
 free rounding128;
 import from FixedFloatText;
 import {
  Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew;
  Bits128__ShR: (Bits128$MachineNew,Nat64$MachineNew) -> Bits128$MachineNew;
 } from Builtin;
 (v:Bits128$MachineNew,n:SingleInteger) := scanBits(s,1,113,-16382,16383);
 low:SingleInteger := Bits128__Trunc64(v) pretend SingleInteger;
 high:SingleInteger := Bits128__Trunc64(Bits128__ShR(v,64 pretend Nat64$MachineNew)) pretend SingleInteger;
 if low~=expectedLow or high~=expectedHigh then {
  if strict? then { print << "FAIL binary128 " << s << newline; error "binary128 test"; }
  rounding128:=rounding128+1;
  print << "ROUNDING128 " << low << " " << high << " " << expectedLow << " " << expectedHigh << newline;
 }
 else { check(true); check(true); }
 check(n=#s+1);
}
#include "float-kernel-cases.as"
positions():()=={
 import from FixedFloatText;
 import {
  Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew;
  Bits128__ShR: (Bits128$MachineNew,Nat64$MachineNew) -> Bits128$MachineNew;
 } from Builtin;
 for j in 1..10 repeat {
  (a:Bits128$MachineNew,i:SingleInteger):=scanBits("xx -16r1.8e1!",3,24,-126,127);
  low:SingleInteger:=Bits128__Trunc64(a) pretend SingleInteger;
  check(low=16rC1C00000); check(i=13);
  (b:Bits128$MachineNew,k:SingleInteger):=scanBits(" .5!",1,113,-16382,16383);
  low:=Bits128__Trunc64(b) pretend SingleInteger;
  high:SingleInteger:=Bits128__Trunc64(Bits128__ShR(b,64 pretend Nat64$MachineNew)) pretend SingleInteger;
  check(low=0); check(high=16r3FFE000000000000); check(k=4);
 }
}
positions();
print << "PASS float kernel: " << checks << "; ROUNDING " << rounding128 << newline;
