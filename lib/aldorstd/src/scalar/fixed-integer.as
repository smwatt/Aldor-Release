---- fixed-integer.as: Fixed-width maps use intrinsic packed signatures; W
---- maps are ordinary.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Fixed-width maps use intrinsic packed signatures; W maps are ordinary.
-- Int/Nat128 are deferred. Packed multiple-result exports remain compiler-
-- blocked; the current supported interface is recorded in doc/Integer.md.
-- MachineNew supplies bootstrap primitive identities, not an operation layer.
#include "axllib"
#library FoundationNames "foundation-names.ao"
import from FoundationNames;
#include "aldorstd-internal/integer-ops.as"
#library NumberScan "number-scan.ao"
#library ScalarSupport "scalar-support.ao"
import from NumberScan, ScalarSupport;
PMap(A,B) ==> A ->* B;
OMap(A,B) ==> A -> B;
PFn1(X,T,R,E) ==> (X:T):R +->* E;
PFn2(X,T,Y,U,R,E) ==> (X:T,Y:U):R +->* E;
PFn4(X,T,Y,U,Z,V,W,S,R,E) ==> (X:T,Y:U,Z:V,W:S):R +->* E;
PFn5(X,T,Y,U,Z,V,W,S,H,J,R,E) ==> (X:T,Y:U,Z:V,W:S,H:J):R +->* E;
OFn1(X,T,R,E) ==> (X:T):R +-> E;
OFn2(X,T,Y,U,R,E) ==> (X:T,Y:U):R +-> E;
OFn4(X,T,Y,U,Z,V,W,S,R,E) ==> (X:T,Y:U,Z:V,W:S):R +-> E;
OFn5(X,T,Y,U,Z,V,W,S,H,J,R,E) ==> (X:T,Y:U,Z:V,W:S,H:J):R +-> E;
IntegerInterface(R,M) ==> with {
 RawType: % -> R;
 raw: % -> R; box: R -> %;
 0: %; 1: %; min: %; max: %;
 zero?: M(%,Boolean); one?: M(%,Boolean);
 +: M((%,%),%); -: M((%,%),%); *: M((%,%),%);
 quo: M((%,%),%); rem: M((%,%),%); mod: M((%,%),%);
 =: M((%,%),Boolean); ~=: M((%,%),Boolean);
 <: M((%,%),Boolean); <=: M((%,%),Boolean);
 >: M((%,%),Boolean); >=: M((%,%),Boolean);
 min: M((%,%),%); max: M((%,%),%);
 integer: Literal -> %;
 coerce: M(SingleInteger,%); toSingle: M(%,SingleInteger);
 scanDigits: M((String,SingleInteger,SingleInteger,SingleInteger),%);
 -- Cached length must equal the current String length; interval and numeric
 -- checks remain active. Intended for successive groups of one stable input.
 scanDigits: M((String,SingleInteger,SingleInteger,SingleInteger,SingleInteger),%);
 scan: M(String,%);
 format: M(%,String); format: M((%,SingleInteger),String);
 <<: M((TextWriter,%),TextWriter);
}
SignedInterface(M) ==> with {
 -: M(%,%); abs: M(%,%);
 positive?: M(%,Boolean); negative?: M(%,Boolean);
}
IntegerMultiInterface ==> with {
 divide: (%,%) -> (%,%);
 scan: (String,SingleInteger) -> (%,SingleInteger);
}
NoMulti(D) ==> {};
WordMulti(D) ==> {
 IntegerDivisionOps(D);
 scan(s:String,i:SingleInteger):(%,SingleInteger) == {
  (v,n) := scanAt(s,i); (per v,n);
 }
}
NoWiden(R) ==> {};
IntegerBody(R,signed?,M,F1,F2,F4,F5,MULTI,EXTRA,Z,O,LO,HI,ADD,SUB,MUL,QUO,REM,MOD,DIV,
            EQ,NE,LT,LE,GT,GE,MIN,MAX,MC,AC,SC,SMALL) ==> {
    IntegerMathOps(R,signed?,M,F1,F2,Z,O,LO,HI,ADD,SUB,MUL,QUO,REM,MOD,DIV,
                   EQ,NE,LT,LE,GT,GE,MIN,MAX,MC,AC,SC);
    RawType(x:%): R == (rep x) pretend R;
    raw(x:%): R == (rep x) pretend R;
    box(x:R): % == per(x pretend Rep);
    import from SingleInteger,Boolean,String,Character,NumberSyntax;
    0: % == per Z(); 1: % == per O();
    min: % == per LO(); max: % == per HI();
    MULTI(DIV);
    EXTRA(R);
    coerce: M(SingleInteger,%) == F1(n,SingleInteger,%,per fromSingle(n));
    local fromSingle(n: SingleInteger): Rep == {
        if n < 0 then {
            if not signed? then error "integer: negative unsigned conversion";
            -- -(n+1) is representable even at the minimum SingleInteger.
            m := -(n+1); t := SMALL(m);
            if (LT(t,Z()) pretend Boolean) or (t pretend SingleInteger) ~= m then
                error "integer: conversion out of range";
            (v,ok) := SC(SUB(Z(),t),O());
            if not (ok pretend Boolean) then error "integer: conversion out of range";
            return v;
        }
        t := SMALL(n);
        if (LT(t,Z()) pretend Boolean) or (t pretend SingleInteger) ~= n then
            error "integer: conversion out of range";
        t;
    }
    local toSingleRaw(x: Rep): SingleInteger == {
        -- Check the reverse conversion; never silently narrow.
        n := (x) pretend SingleInteger;
        if not signed? and n<0 then error "integer: conversion out of range";
        if signed? and (LT(x,Z()) pretend Boolean) then {
            m := SUB(Z(),ADD(x,O()));
            t := m pretend SingleInteger;
            if t < 0 then error "integer: conversion out of range";
            n := -t-1;
        }
        if NE(fromSingle(n),x) pretend Boolean then error "integer: conversion out of range";
        n;
    }
    toSingle: M(%,SingleInteger) == F1(x,%,SingleInteger,toSingleRaw(rep x));
    local digits(s: String,first: SingleInteger,limit: SingleInteger,
                 radix: SingleInteger,neg: Boolean,length: SingleInteger): Rep == {
        checkRadix radix;
        if length<0 or first < 1 or limit > length+1 or first >= limit then
            error "integer: invalid digit interval";
        base := SMALL(radix);
        x := Z(); i := first;
        while i < limit repeat {
            d := digitValue(s.i);
            if d < 0 or d >= radix then error "integer: invalid digit";
            (p,ok) := MC(x,base);
            if not (ok pretend Boolean) then error "integer: scanned value out of range";
            digit := SMALL(d);
            if neg and signed? then {
                (v,valid) := SC(p,digit);
                if not (valid pretend Boolean) then error "integer: scanned value out of range";
                x := v;
            }
            else {
                (v,valid) := AC(p,digit);
                if not (valid pretend Boolean) then error "integer: scanned value out of range";
                x := v;
            }
            i := i+1;
            -- A normal group does not need a repeated String length scan.
            if i<=length and s.i=char "__" then i := advance(s,i-1,length);
        }
        if i ~= limit then error "integer: continuation crosses digit limit";
        if neg and not signed? and not (EQ(x,Z()) pretend Boolean) then
            error "integer: negative unsigned input";
        x;
    }
    scanDigits: M((String,SingleInteger,SingleInteger,SingleInteger),%) ==
        F4(s,String,i,SingleInteger,j,SingleInteger,r,SingleInteger,%,per digits(s,i,j,r,false,#s));
    scanDigits: M((String,SingleInteger,SingleInteger,SingleInteger,SingleInteger),%) ==
        F5(s,String,i,SingleInteger,j,SingleInteger,r,SingleInteger,n,SingleInteger,%,per digits(s,i,j,r,false,n));
    local scanAt(s: String,i: SingleInteger): (Rep,SingleInteger) == {
        (neg,r,first,limit,frac,expon,next,floating?) := lex(s,i);
        if floating? then error "integer: floating syntax";
        (digits(s,first,limit,r,neg,#s),next);
    }
    scan: M(String,%) == F1(s,String,%,per scanAll(s));
    local scanAll(s: String): Rep == {
        (x: Rep,i: SingleInteger) := scanAt(s,1);
        if i ~= #s+1 then error "integer: unconsumed input";
        x;
    }
    -- genLit uses the ordinary carrier ABI; do not duplicate this export.
    integer(l:Literal): % == per scanAll(string(l)$String);
    format: M(%,String) == F1(x,%,String,formatRadix(rep x,10));
    format: M((%,SingleInteger),String) == F2(x,%,r,SingleInteger,String,formatRadix(rep x,r));
    local formatRadix(x: Rep,radix: SingleInteger): String == {
        checkRadix radix;
        base := SMALL(radix); v := x;
        neg := LT(v,Z()) pretend Boolean;
        n: SingleInteger := 1; t := QUO(v,base);
        while not (EQ(t,Z()) pretend Boolean) repeat { n := n+1; t := QUO(t,base); }
        prefix: SingleInteger := if neg then 1 else 0;
        if radix ~= 10 then prefix := prefix + (if radix < 10 then 2 else 3);
        s: String := new(prefix+n,char "0");
        if neg then s.1 := char "-";
        if radix ~= 10 then {
            k: SingleInteger := if neg then 2 else 1;
            if radix >= 10 then { s.k := digitCharacter(radix quo 10); k := k+1; }
            s.k := digitCharacter(radix rem 10); s.(k+1) := char "r";
        }
        k := prefix+n;
        repeat {
            (q,r) := DIV(v,base);
            if neg then r := SUB(Z(),r);
            s.k := digitCharacter(r pretend SingleInteger);
            k := k-1; v := q;
            if k = prefix then break;
        }
        s;
    }
    <<: M((TextWriter,%),TextWriter) == F2(w,TextWriter,x,%,TextWriter,{
        write!(w,formatRadix(rep x,10)); w;
    });
}
smallInt16(n: SingleInteger): Int16$MachineNew == n pretend Int16$MachineNew;
smallInt32(n: SingleInteger): Int32$MachineNew == n pretend Int32$MachineNew;
smallInt64(n: SingleInteger): Int64$MachineNew == n pretend Int64$MachineNew;
smallNat16(n: SingleInteger): Nat16$MachineNew == n pretend Nat16$MachineNew;
smallNat32(n: SingleInteger): Nat32$MachineNew == n pretend Nat32$MachineNew;
smallNat64(n: SingleInteger): Nat64$MachineNew == n pretend Nat64$MachineNew;
smallIntW(n: SingleInteger): IntW$MachineNew == n pretend IntW$MachineNew;
smallNatW(n: SingleInteger): NatW$MachineNew == n pretend NatW$MachineNew;


Int16: IntegerInterface(Int16$MachineNew,PMap) with SignedInterface(PMap) == add IntegerBody(Int16$MachineNew,true,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,NoWiden,
 Int16__Zero,Int16__One,Int16__MinVal,Int16__MaxVal,
 Int16__Add,Int16__Sub,Int16__Mul,Int16__Quo,Int16__Rem,Int16__Mod,Int16__Div,
 Int16__EQ,Int16__NE,Int16__LT,Int16__LE,Int16__GT,Int16__GE,Int16__Min,Int16__Max,
 Int16__MulChk,Int16__AddChk,Int16__SubChk,smallInt16);

FromInt16(R) ==> {
 import from Int16;
 import { Int16ToInt32: Int16$MachineNew -> R; } from Builtin;
 coerce(x:Int16):* % == per Int16ToInt32(raw(x)$Int16 pretend Int16$MachineNew);
}
Int32: IntegerInterface(Int32$MachineNew,PMap) with SignedInterface(PMap) with { coerce: Int16 ->* %; } == add IntegerBody(Int32$MachineNew,true,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,FromInt16,
 Int32__Zero,Int32__One,Int32__MinVal,Int32__MaxVal,
 Int32__Add,Int32__Sub,Int32__Mul,Int32__Quo,Int32__Rem,Int32__Mod,Int32__Div,
 Int32__EQ,Int32__NE,Int32__LT,Int32__LE,Int32__GT,Int32__GE,Int32__Min,Int32__Max,
 Int32__MulChk,Int32__AddChk,Int32__SubChk,smallInt32);

FromInt32(R) ==> {
 import from Int32;
 import { Int32ToInt64: Int32$MachineNew -> R; } from Builtin;
 coerce(x:Int32):* % == per Int32ToInt64(raw(x)$Int32 pretend Int32$MachineNew);
}
Int64: IntegerInterface(Int64$MachineNew,PMap) with SignedInterface(PMap) with { coerce: Int32 ->* %; } == add IntegerBody(Int64$MachineNew,true,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,FromInt32,
 Int64__Zero,Int64__One,Int64__MinVal,Int64__MaxVal,
 Int64__Add,Int64__Sub,Int64__Mul,Int64__Quo,Int64__Rem,Int64__Mod,Int64__Div,
 Int64__EQ,Int64__NE,Int64__LT,Int64__LE,Int64__GT,Int64__GE,Int64__Min,Int64__Max,
 Int64__MulChk,Int64__AddChk,Int64__SubChk,smallInt64);

Nat16: IntegerInterface(Nat16$MachineNew,PMap) == add IntegerBody(Nat16$MachineNew,false,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,NoWiden,
 Nat16__Zero,Nat16__One,Nat16__MinVal,Nat16__MaxVal,
 Nat16__Add,Nat16__Sub,Nat16__Mul,Nat16__Quo,Nat16__Rem,Nat16__Mod,Nat16__Div,
 Nat16__EQ,Nat16__NE,Nat16__LT,Nat16__LE,Nat16__GT,Nat16__GE,Nat16__Min,Nat16__Max,
 Nat16__MulChk,Nat16__AddChk,Nat16__SubChk,smallNat16);

FromNat16(R) ==> {
 import from Nat16;
 import { Nat16ToNat32: Nat16$MachineNew -> R; } from Builtin;
 coerce(x:Nat16):* % == per Nat16ToNat32(raw(x)$Nat16 pretend Nat16$MachineNew);
}
Nat32: IntegerInterface(Nat32$MachineNew,PMap) with { coerce: Nat16 ->* %; } == add IntegerBody(Nat32$MachineNew,false,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,FromNat16,
 Nat32__Zero,Nat32__One,Nat32__MinVal,Nat32__MaxVal,
 Nat32__Add,Nat32__Sub,Nat32__Mul,Nat32__Quo,Nat32__Rem,Nat32__Mod,Nat32__Div,
 Nat32__EQ,Nat32__NE,Nat32__LT,Nat32__LE,Nat32__GT,Nat32__GE,Nat32__Min,Nat32__Max,
 Nat32__MulChk,Nat32__AddChk,Nat32__SubChk,smallNat32);

FromNat32(R) ==> {
 import from Nat32;
 import { Nat32ToNat64: Nat32$MachineNew -> R; } from Builtin;
 coerce(x:Nat32):* % == per Nat32ToNat64(raw(x)$Nat32 pretend Nat32$MachineNew);
}
Nat64: IntegerInterface(Nat64$MachineNew,PMap) with { coerce: Nat32 ->* %; } == add IntegerBody(Nat64$MachineNew,false,PMap,PFn1,PFn2,PFn4,PFn5,NoMulti,FromNat32,
 Nat64__Zero,Nat64__One,Nat64__MinVal,Nat64__MaxVal,
 Nat64__Add,Nat64__Sub,Nat64__Mul,Nat64__Quo,Nat64__Rem,Nat64__Mod,Nat64__Div,
 Nat64__EQ,Nat64__NE,Nat64__LT,Nat64__LE,Nat64__GT,Nat64__GE,Nat64__Min,Nat64__Max,
 Nat64__MulChk,Nat64__AddChk,Nat64__SubChk,smallNat64);

SInt: IntegerInterface(IntW$MachineNew,OMap) with SignedInterface(OMap) with IntegerMultiInterface == add IntegerBody(IntW$MachineNew,true,OMap,OFn1,OFn2,OFn4,OFn5,WordMulti,NoWiden,
 IntW__Zero,IntW__One,IntW__MinVal,IntW__MaxVal,
 IntW__Add,IntW__Sub,IntW__Mul,IntW__Quo,IntW__Rem,IntW__Mod,IntW__Div,
 IntW__EQ,IntW__NE,IntW__LT,IntW__LE,IntW__GT,IntW__GE,IntW__Min,IntW__Max,
 IntW__MulChk,IntW__AddChk,IntW__SubChk,smallIntW);

SNat: IntegerInterface(NatW$MachineNew,OMap) with IntegerMultiInterface == add IntegerBody(NatW$MachineNew,false,OMap,OFn1,OFn2,OFn4,OFn5,WordMulti,NoWiden,
 NatW__Zero,NatW__One,NatW__MinVal,NatW__MaxVal,
 NatW__Add,NatW__Sub,NatW__Mul,NatW__Quo,NatW__Rem,NatW__Mod,NatW__Div,
 NatW__EQ,NatW__NE,NatW__LT,NatW__LE,NatW__GT,NatW__GE,NatW__Min,NatW__Max,
 NatW__MulChk,NatW__AddChk,NatW__SubChk,smallNatW);

-- Full native domains are nominally independent of legacy SInt/SNat. Keep
-- their ordinary Word calling convention while representation migration
-- proceeds; no BoxType or allocation-free Box guarantee is implied here.
-- Append these declarations to preserve the existing module's source prefix.
NativeSignedExtra(R) ==> {
    sgn(x: %): % == if negative? x then (0@% - 1@%) else if zero? x then 0 else 1;
}
NativeUnsignedExtra(R) ==> {
    sgn(x: %): Int == {
        import from Int;
        if zero? x then 0 else 1;
    }
}
Int: IntegerInterface(IntW$MachineNew, OMap)
    with SignedInterface(OMap) with IntegerMultiInterface with { sgn: % -> %; }
== add IntegerBody(IntW$MachineNew, true, OMap, OFn1, OFn2, OFn4, OFn5,
    WordMulti, NativeSignedExtra,
    IntW__Zero, IntW__One, IntW__MinVal, IntW__MaxVal,
    IntW__Add, IntW__Sub, IntW__Mul, IntW__Quo, IntW__Rem, IntW__Mod, IntW__Div,
    IntW__EQ, IntW__NE, IntW__LT, IntW__LE, IntW__GT, IntW__GE, IntW__Min, IntW__Max,
    IntW__MulChk, IntW__AddChk, IntW__SubChk, smallIntW);

Nat: IntegerInterface(NatW$MachineNew, OMap) with IntegerMultiInterface
    with { sgn: % -> Int; }
== add IntegerBody(NatW$MachineNew, false, OMap, OFn1, OFn2, OFn4, OFn5,
    WordMulti, NativeUnsignedExtra,
    NatW__Zero, NatW__One, NatW__MinVal, NatW__MaxVal,
    NatW__Add, NatW__Sub, NatW__Mul, NatW__Quo, NatW__Rem, NatW__Mod, NatW__Div,
    NatW__EQ, NatW__NE, NatW__LT, NatW__LE, NatW__GT, NatW__GE, NatW__Min, NatW__Max,
    NatW__MulChk, NatW__AddChk, NatW__SubChk, smallNatW);

-- The public parameter results use Int; primitive identities stay private
-- to this implementation. Widths come exclusively from the FOAM specification.
local primitiveSFixBits(): IntW$MachineNew == {
    import { SFixBits: () -> IntW$MachineNew; } from Builtin;
    SFixBits();
}
local primitiveSFloBits(): IntW$MachineNew == {
    import { SFloBits: () -> IntW$MachineNew; } from Builtin;
    SFloBits();
}

SFixBits(): Int == box(primitiveSFixBits())$Int;
SFloBits(): Int == box(primitiveSFloBits())$Int;
