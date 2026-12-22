---- crt-residues.as: Private two-prime representation of Z/(p1*p2), with
---- p1<p2<2^32.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Private two-prime representation of Z/(p1*p2), with p1<p2<2^32.
-- Components use the existing generic modular formulas; both encoded residues
-- fit 32 bits. Packing two into one native word changes no transform code.
-- Inverses are defined for units, not every nonzero composite-ring element.
PackedCRTBody(A,B,P1,P2) ==> add {
 Rep==Nat;
 F1==A;F2==B;
 import from Nat,SingleInteger,F1,F2;
 inline from Nat,F1,F2;
 Bits ==> Bits64$MachineNew;
 import {Bits64__ShR:(Bits,NatW$MachineNew)->Bits;
         Bits64__ShL:(Bits,NatW$MachineNew)->Bits;
         Bits64__And:(Bits,Bits)->Bits;
         Bits64__Or:(Bits,Bits)->Bits;} from Builtin;
 local p1:Nat==P1;local p2:Nat==P2;
 local width:Nat==32@SingleInteger pretend Nat;
 local mask32:Nat==4294967295@SingleInteger pretend Nat;
 local inverseP1:F2:=inverse(encode(p1)$F2)$F2;
 local lo(x:%):F1==(Bits64__And(rep(x) pretend Bits,mask32 pretend Bits) pretend Nat) pretend F1;
 local hi(x:%):F2==(Bits64__ShR(rep(x) pretend Bits,width pretend NatW$MachineNew) pretend Nat) pretend F2;
 local packed(a:F1,b:F2):%==per(Bits64__Or((a pretend Nat) pretend Bits,
  Bits64__ShL((b pretend Nat) pretend Bits,width pretend NatW$MachineNew)) pretend Nat);
 modulus:Nat==p1*p2;
 encode(v:Nat):%==packed(encode(v)$F1,encode(v)$F2);
 decode(x:%):Nat=={
  r1:=decode(lo x)$F1;r2:=decode(hi x)$F2;
  difference:=if r2>=r1 then r2-r1 else p2-(r1-r2);
  t:=decode((encode(difference)$F2)*inverseP1)$F2;
  -- 0<=r1+p1*t<p1*p2<2^64, so this reconstruction is exact in Nat.
  r1+p1*t;
 }
 0:%==encode(0@Nat);1:%==encode(1@Nat);
 (x:%)+(y:%):%==packed(lo(x)+lo(y),hi(x)+hi(y));
 (x:%)-(y:%):%==packed(lo(x)-lo(y),hi(x)-hi(y));
 (x:%)*(y:%):%==packed(lo(x)*lo(y),hi(x)*hi(y));
 inverse(x:%):%==packed(inverse(lo x)$F1,inverse(hi x)$F2);
 power(x:%,e:Nat):%=={
  r:%:=1;two:Nat:=1+1;
  while e~=0 repeat {if e rem two~=0 then r:=r*x;e:=e quo two;if e~=0 then x:=x*x;}r;
 }
}
