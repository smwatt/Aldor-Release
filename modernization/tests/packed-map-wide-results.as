-- Ordinary Type storage explicitly uses Generic for the full128 raw value.
#include "aldorstd"
macro R==Nat128$MachineNew;
macro N==Nat64$MachineNew;
import from SingleInteger,Boolean,String,TextWriter;
import {Nat128__One:()->R; Nat128__Add:(R,R)->R;
 Nat128__Mul2n:(R,N)->R; Nat64ToNat128:N->R;
 Nat128__Quo:(R,R)->R; Nat128__Rem:(R,R)->R;
 Nat128__EQ:(R,R)->Bits1$MachineNew;} from Builtin;
raw(x:R):R==x;
box(x:R):R==x;
fullValue?(x:R,n:SingleInteger):Boolean=={
  value:R:=x;
  divisor:R:=Nat128__Mul2n(Nat128__One(),(64@SingleInteger) pretend N);
  high:R:=Nat128__Quo(value,divisor);
  low:R:=Nat128__Rem(value,divisor);
  (Nat128__EQ(high,Nat64ToNat128((65536@SingleInteger) pretend N)) pretend Boolean)
   and (Nat128__EQ(low,Nat64ToNat128(n pretend N)) pretend Boolean);
 }
;
direct128():*R==Nat128__Add(Nat128__Mul2n(Nat128__One(),(80@SingleInteger) pretend N),Nat128__One());
directBump(x:R):*R==Nat128__Add(x,Nat128__One());
PackedValue:with {
 RawType:%->R; raw:%->R; box:R->%;
 make:()->*%; bump:%->*%; bounce:%->*%; valid?:(%,SingleInteger)->Boolean;
}==add {
 Rep==Generic(R);
 import from Rep;
 RawType(x:%):R==retract(rep x); raw(x:%):R==retract(rep x); box(x:R):%==per coerce(x);
 make():*%==per coerce(Nat128__Add(Nat128__Mul2n(Nat128__One(),(80@SingleInteger) pretend N),Nat128__One()));
 bump(x:%):*%==per coerce(Nat128__Add(retract(rep x),Nat128__One()));
 bounce(x:%):*%==x;
 valid?(x:%,n:SingleInteger):Boolean==fullValue?(retract(rep x),n);}
-- CLIENT
import from PackedValue;
local checks:SingleInteger:=0;
verify(ok:Boolean):()=={
 free checks;
 if not ok then {
#if FORCE_FALSE
        if checks=12 then error "Packed forced verification failure";
#endif
        error "Packed embedding verification failure";
    }
 checks:=checks+1;
}
x:=make(); verify(valid?(x,1));
#if SEPARATED_CONTROL
p:=make(); y:=bump(p);
p1:=make(); p2:=bump(p1); z:=bump(p2);
p3:=make(); p4:=bump(p3); u:=bounce(p4);
#else
y:=bump(make());
z:=bump(bump(make()));
u:=bounce(bump(make()));
#endif
verify(valid?(y,2)); verify(valid?(z,3)); verify(valid?(u,2));
local first:Nat128$MachineNew:=direct128();
local second:Nat128$MachineNew:=directBump(direct128());
verify(fullValue?(first,1)); verify(fullValue?(second,2));
import {StoForceGC:()->();} from Builtin;
StoForceGC();
verify(valid?(x,1)); verify(valid?(y,2));
verify(valid?(z,3)); verify(valid?(u,2));
verify(fullValue?(first,1)); verify(fullValue?(second,2));
#if FORCE_FALSE
verify(false);
#endif
print << "PACKED EMBEDDINGS PASS=" << checks << " FAIL=0 SKIP=0" << newline;
