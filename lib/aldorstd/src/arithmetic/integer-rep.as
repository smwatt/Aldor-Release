---- integer-rep.as: Private primitive identities shared by the small public
---- entry points/core.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Private primitive identities shared by the small public entry points/core.
BValue ==> Box$MachineNew;
BWord ==> Word$MachineNew;
BBits ==> Bits64$MachineNew;
BNat ==> NatW$MachineNew;
BIntW ==> IntW$MachineNew;
BGar ==> Gar$MachineNew;
BFlag ==> Bits1$MachineNew;
import {
 SizeOfWord:()->SingleInteger;
 SIntTimes:(SingleInteger,SingleInteger)->SingleInteger;
 BoolAnd:(Bool$MachineNew,Bool$MachineNew)->Bool$MachineNew;
 IntW__Zero:()->BIntW; IntW__One:()->BIntW;
 IntW__Add:(BIntW,BIntW)->BIntW; IntW__Sub:(BIntW,BIntW)->BIntW;
 IntW__Quo:(BIntW,BIntW)->BIntW;IntW__Rem:(BIntW,BIntW)->BIntW;
 IntW__Div:(BIntW,BIntW)->(BIntW,BIntW);IntW__Mod:(BIntW,BIntW)->BIntW;
 IntW__IsNeg:BIntW->Bits1$MachineNew;
 NatW__Sub:(BNat,BNat)->BNat; NatW__EQ:(BNat,BNat)->Bits1$MachineNew;
 NatW__Zero:()->BNat; NatW__MaxVal:()->BNat;
 IsBoxIData:BValue->Bool$MachineNew; TryBoxIData:BWord->(BValue,Bool$MachineNew);
 UnboxIData:BValue->BWord; BoxGar:BGar->BValue; UnboxGar:BValue->BGar;
 Chain64__MulLoHI:(BBits,BBits)->(BBits,BBits);
 Chain64__DivStep:(BBits,BBits,BBits)->(BBits,BBits);
 Bits64__ShL:(BBits,BNat)->BBits; Bits64__ShR:(BBits,BNat)->BBits;
 Bits64__Or:(BBits,BBits)->BBits; Bits64__And:(BBits,BBits)->BBits;
 NatW__AddChk:(BNat,BNat)->(BNat,BFlag);
 NatW__MulChk:(BNat,BNat)->(BNat,BFlag);
 SIntLength:SingleInteger->SingleInteger;
} from Builtin;

-- Shared primitive-only extraction after 0<count<=W and first<W validation.
-- Nat may have a different width from the fixed Bits64 helper carrier; use
-- max(Nat) and W for the mask and limb arithmetic. The current library
-- execution target remains native64; no Int128/Nat128 domain is required.
NativeWordWidth ==> (SIntTimes(SizeOfWord(),8@SingleInteger) pretend Nat);
NativeWordFragment(VALUE,FIRST,COUNT,WIDTH) ==> {
 fragmentValue:Nat:=VALUE;
 if FIRST~=0 then fragmentValue:=Bits64__ShR(fragmentValue pretend BBits,FIRST pretend BNat) pretend Nat;
 if COUNT<WIDTH then fragmentValue:=Bits64__And(fragmentValue pretend BBits,Bits64__ShR(max@Nat pretend BBits,(WIDTH-COUNT) pretend BNat)) pretend Nat;
 fragmentValue;
}
