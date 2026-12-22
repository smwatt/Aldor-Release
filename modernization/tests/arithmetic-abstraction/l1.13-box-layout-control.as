-- Ordinary Box transport is not an intrinsic DataType scalar representation.
#include "axllib"
import from SingleInteger,Boolean;
B==Box$MachineNew;
W==Word$MachineNew;
import from B;
import {TryBoxIData:W->(B,Bool$MachineNew);UnboxIData:B->W;}from Builtin;
ordinaryIdentity(T:Type,x:T):T==x;
export {boxLayoutEcho:SingleInteger->SingleInteger;}to Foreign C;
boxLayoutEcho(n:SingleInteger):SingleInteger=={
 (b,okay):=TryBoxIData(n pretend W);
 if not(okay pretend Boolean)then error "box fixture: out of range";
 v:B:=ordinaryIdentity(B,b);UnboxIData(v)pretend SingleInteger;
}
