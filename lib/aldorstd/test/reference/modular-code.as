#include "axllib"
#include "storage.as"
#library Mod "modular.ao"
import from Mod;
FieldTest(F:ModularArithmetic):with {run:(Nat,Nat,Nat)->Nat;}==add {
 import from F,Nat,SingleInteger;
 inline from F,Nat;
 run(op:Nat,a:Nat,b:Nat):Nat=={
  x:=encode(a)$F;y:=encode(b)$F;
  if op=0 then decode x;
  else if op=1 then decode(x+y);
  else if op=2 then decode(x-y);
  else if op=3 then decode(x*y);
  else if op=4 then decode power(x,b);
  else decode inverse x;
 }
}
import from Nat,SingleInteger,Boolean;
local operate:(Nat,Nat,Nat)->Nat;
export {mConfigure:(Nat,Nat,Nat)->();mRun:(Nat,Nat,Nat)->Nat;} to Foreign C;
mConfigure(p:Nat,bits:Nat,method:Nat):()=={
 free operate;
 if method=0 then operate:=run$FieldTest(OrdinaryResidues(p,bits));
 else if method=1 then operate:=run$FieldTest(BarrettResidues(p,bits));
 else operate:=run$FieldTest(MontgomeryResidues(p,bits));
}
mRun(op:Nat,a:Nat,b:Nat):Nat==operate(op,a,b);
