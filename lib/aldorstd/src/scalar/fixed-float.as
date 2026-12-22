---- fixed-float.as: Fixed floating scalar domains with direct Builtin
---- operations.
----
---- This file is part of Aldor.
----
---- Aldor is licensed under the Apache License, Version 2.0.
----
---- See legal/LICENSE in the Aldor distribution for details.
----
---- Copyright (C) 2026 Stephen M. Watt.

-- Fixed floating scalar domains with direct Builtin operations.
-- Public Float128 awaits intrinsic user-domain representation. Native packed
-- results across non-inlined domain calls also have an active compiler referral.
#include "axllib"
#library FoundationNames "foundation-names.ao"
import from FoundationNames;
#include "aldorstd-internal/flo-ops.as"
#library NumberScan "number-scan.ao"
#library ScalarSupport "scalar-support.ao"
import from NumberScan, ScalarSupport;
-- Text conversion is deliberately separate from the small scalar interfaces.
-- Binary-radix conversion rounds an integer prefix plus sticky bit directly to
-- the target IEEE format. Other radices use a bounded integer significand and
-- normalized Float128 scaling; this path is NOT guaranteed correctly rounded.
FixedFloatText: with {
    scanBits: (String,SingleInteger,SingleInteger,SingleInteger,SingleInteger) ->
        (Bits128$MachineNew,SingleInteger);
} == add {
    U ==> Nat128$MachineNew;
    F ==> Flo128$MachineNew;
    B ==> Bits128$MachineNew;
    N ==> Nat64$MachineNew;
    import from Boolean,SingleInteger,Character,String,NumberSyntax;
    import {
        Nat128__Zero: () -> U; Nat128__One: () -> U; Nat128__MaxVal: () -> U;
        Nat128__Add: (U,U) -> U; Nat128__Sub: (U,U) -> U; Nat128__Mul: (U,U) -> U;
        Nat128__Quo: (U,U) -> U; Nat128__Rem: (U,U) -> U;
        Nat128__EQ: (U,U) -> Bits1$MachineNew;
        Nat128__GT: (U,U) -> Bits1$MachineNew;
        Nat128__GE: (U,U) -> Bits1$MachineNew;
        Nat128__Mul2n: (U,N) -> U; Nat128__Quo2n: (U,N) -> U;
        Nat128ToFlo128: U -> F;
        Nat64ToNat128: Nat64$MachineNew -> U;
        Flo128__Zero: () -> F; Flo128__One: () -> F;
        Flo128__Mul: (F,F) -> F; Flo128__Div: (F,F) -> F;
        Flo128__IsZero: F -> Bits1$MachineNew;
        Flo128__IsFinite: F -> Bits1$MachineNew;
        Flo128__BitcastBits128: F -> B;
        Flo128ToFlo16: F -> Flo16$MachineNew;
        Flo128ToFlo32: F -> Flo32$MachineNew;
        Flo128ToFlo64: F -> Flo64$MachineNew;
        Flo16__BitcastBits16: Flo16$MachineNew -> Bits16$MachineNew;
        Flo32__BitcastBits32: Flo32$MachineNew -> Bits32$MachineNew;
        Flo64__BitcastBits64: Flo64$MachineNew -> Bits64$MachineNew;
        Convert128__ZeroExtend16: Bits16$MachineNew -> B;
        Convert128__ZeroExtend32: Bits32$MachineNew -> B;
        Convert128__ZeroExtend64: Bits64$MachineNew -> B;
    } from Builtin;
    z ==> Nat128__Zero(); u ==> Nat128__One();
    smallU(n: SingleInteger): U == Nat64ToNat128(n pretend Nat64$MachineNew);
    plusRaw(a: U,b: U): U == Nat128__Add(a,b);
    sub(a: U,b: U): U == Nat128__Sub(a,b);
    mul(a: U,b: U): U == Nat128__Mul(a,b);
    quotient(a: U,b: U): U == Nat128__Quo(a,b);
    eq(a: U,b: U): Boolean == Nat128__EQ(a,b) pretend Boolean;
    gt(a: U,b: U): Boolean == Nat128__GT(a,b) pretend Boolean;
    ge(a: U,b: U): Boolean == Nat128__GE(a,b) pretend Boolean;
    shl(a: U,n: SingleInteger): U == Nat128__Mul2n(a,n pretend N);
    shr(a: U,n: SingleInteger): U == Nat128__Quo2n(a,n pretend N);
    pow2(n: SingleInteger): U == shl(u,n);
    width(p: SingleInteger): SingleInteger == {
        p=11 => 16; p=24 => 32; p=53 => 64; 128;
    }
    sign(neg: Boolean,p: SingleInteger): U == if neg then pow2(width(p)-1) else z;
    infinity(neg: Boolean,p: SingleInteger,emin: SingleInteger,emax: SingleInteger): B ==
        plusRaw(sign(neg,p),shl(smallU(emax+2-emin),p-1)) pretend B;
    -- n significant bits of prefix, followed by discarded bits of which sticky
    -- records whether any was nonzero. value = (prefix + tail)*2^e.
    binary(prefix: U,n: SingleInteger,e: SingleInteger,sticky: Boolean,
           neg: Boolean,p: SingleInteger,emin: SingleInteger,emax: SingleInteger): B == {
        if n=0 then return sign(neg,p) pretend B;
        lead := e+n-1;
        if lead>emax then return infinity(neg,p,emin,emax);
        if lead<emin-p then return sign(neg,p) pretend B;
        quantum := max(lead-p+1,emin-p+1);
        cut := quantum-e;
        sig := prefix;
        if cut>0 then {
            if cut>n then sig := z;
            else {
                half := pow2(cut-1);
                sig := shr(prefix,cut);
                rest := sub(prefix,shl(sig,cut));
                odd? := not eq(Nat128__Rem(sig,plusRaw(u,u)),z);
                if gt(rest,half) or (eq(rest,half) and (sticky or odd?)) then
                    sig := plusRaw(sig,u);
            }
        }
        else if cut<0 then sig := shl(prefix,-cut);
        if ge(sig,pow2(p)) then { sig := shr(sig,1); quantum := quantum+1; }
        if eq(sig,z) then return sign(neg,p) pretend B;
        if ge(sig,pow2(p-1)) then {
            lead := quantum+p-1;
            if lead>emax then return infinity(neg,p,emin,emax);
            exponent := smallU(lead+1-emin);
            sig := plusRaw(shl(exponent,p-1),sub(sig,pow2(p-1)));
        }
        plusRaw(sig,sign(neg,p)) pretend B;
    }
    binaryScan(s: String,first: SingleInteger,limit: SingleInteger,
               k: SingleInteger,e: SingleInteger,neg: Boolean,
               p: SingleInteger,emin: SingleInteger,emax: SingleInteger): B == {
        prefix := z; n: SingleInteger := 0; skipped: SingleInteger := 0;
        sticky: Boolean := false; i := first;
        while i<limit repeat {
            if s.i ~= char "." then {
                d := digitValue(s.i); bit := k-1;
                while bit>=0 repeat {
                    factor: SingleInteger := 1;
                    for j in 1..bit repeat factor := factor+factor;
                    b := (d quo factor) rem 2;
                    if n>0 or b~=0 then {
                        if n<120 then { prefix := plusRaw(shl(prefix,1),smallU(b)); n := n+1; }
                        else { skipped := skipped+1; sticky := sticky or b~=0; }
                    }
                    bit := bit-1;
                }
            }
            i := advance(s,i);
        }
        binary(prefix,n,k*e+skipped,sticky,neg,p,emin,emax);
    }
    roundedBits(x: F,p: SingleInteger): B == {
        p=11 => Convert128__ZeroExtend16(Flo16__BitcastBits16(Flo128ToFlo16(x)));
        p=24 => Convert128__ZeroExtend32(Flo32__BitcastBits32(Flo128ToFlo32(x)));
        p=53 => Convert128__ZeroExtend64(Flo64__BitcastBits64(Flo128ToFlo64(x)));
        Flo128__BitcastBits128(x);
    }
    generalScan(s: String,first: SingleInteger,limit: SingleInteger,
                radix: SingleInteger,e: SingleInteger,neg: Boolean,
                p: SingleInteger,emin: SingleInteger,emax: SingleInteger): B == {
        base := smallU(radix); prefix := z; power := u;
        kept: SingleInteger := 0; dropped: SingleInteger := 0;
        full?: Boolean := false; i := first;
        while i<limit repeat {
            if s.i ~= char "." then {
                d := smallU(digitValue(s.i));
                if kept>0 or not eq(d,z) then {
                    if full? or gt(prefix,quotient(sub(Nat128__MaxVal(),d),base)) then {
                        full? := true; dropped := dropped+1;
                    }
                    else {
                        prefix := plusRaw(mul(prefix,base),d);
                        if kept>0 then power := mul(power,base);
                        kept := kept+1;
                    }
                }
            }
            i := advance(s,i);
        }
        if kept=0 then return sign(neg,p) pretend B;
        e := e+dropped+kept-1;
        if e>20000 then return infinity(neg,p,emin,emax);
        if e < -21000 then return sign(neg,p) pretend B;
        x := Flo128__Div(Nat128ToFlo128(prefix),Nat128ToFlo128(power));
        rb := Nat128ToFlo128(base);
        while e~=0 repeat {
            count := min(abs e,128); n := count;
            factor := Flo128__One(); b := rb;
            while n>0 repeat {
                if n rem 2=1 then factor := Flo128__Mul(factor,b);
                n := n quo 2;
                if n>0 then b := Flo128__Mul(b,b);
            }
            if e>0 then { x := Flo128__Mul(x,factor); e := e-count; }
            else { x := Flo128__Div(x,factor); e := e+count; }
            if (Flo128__IsZero(x) pretend Boolean) or
               not (Flo128__IsFinite(x) pretend Boolean) then break;
        }
        bits := roundedBits(x,p) pretend U;
        plusRaw(bits,sign(neg,p)) pretend B;
    }
    scanBits(s: String,i: SingleInteger,p: SingleInteger,
             emin: SingleInteger,emax: SingleInteger): (B,SingleInteger) == {
        (neg,radix,first,limit,frac,exp,next,floating?) := lex(s,i);
        k: SingleInteger := 0; r := radix;
        while r rem 2=0 repeat { k := k+1; r := r quo 2; }
        if r=1 then (binaryScan(s,first,limit,k,exp-frac,neg,p,emin,emax),next)
        else (generalScan(s,first,limit,radix,exp-frac,neg,p,emin,emax),next);
    }
}

LegacyFloatMap(A,B) ==> A ->* B;
PFn1(X,T,R,E) ==> (X:T):R +->* E;
PFn2(X,T,Y,U,R,E) ==> (X:T,Y:U):R +->* E;
FloatInterface(R) ==> with {
 RawType: % -> R;
 raw: % -> R; box: R -> %;
 0: %; 1: %; min: %; max: %; epsilon: %;
 minNormal: %; minSubnormal: %; infinity: %; nan: %;
 +: (%,%) ->* %; -: (%,%) ->* %; *: (%,%) ->* %; /: (%,%) ->* %;
 -: % ->* %; abs: % ->* %;
 =: (%,%) ->* Boolean; ~=: (%,%) ->* Boolean;
 <: (%,%) ->* Boolean; <=: (%,%) ->* Boolean;
 >: (%,%) ->* Boolean; >=: (%,%) ->* Boolean;
 min: (%,%) ->* %; max: (%,%) ->* %;
 zero?: % ->* Boolean; finite?: % ->* Boolean; infinite?: % ->* Boolean;
 nan?: % ->* Boolean; signBit?: % ->* Boolean; negative?: % ->* Boolean;
 coerce: SingleInteger ->* %;
 scan: String ->* %;
 float: Literal -> %; integer: Literal -> %;
}
NoFloatWiden(R) ==> {};
FloatFrom16(R) ==> {
 import from Float16;
 import { Flo16ToFlo32: Flo16$MachineNew -> R; } from Builtin;
 coerce(x:Float16):* % == per Flo16ToFlo32(raw(x)$Float16 pretend Flo16$MachineNew);
}
FloatFrom32(R) ==> {
 import from Float32;
 import { SFloToDFlo: Flo32$MachineNew -> R; } from Builtin;
 coerce(x:Float32):* % == per SFloToDFlo(raw(x)$Float32 pretend Flo32$MachineNew);
}
FloatBody(R,p,emin,emax,Z,O,LO,HI,EPS,MN,ADD,SUB,MUL,DIV,NEG,ABS,
          EQ,NE,LT,LE,GT,GE,MIN,MAX,IZ,FIN,INF,NAN,SIGN,DECODE,CONVERT,EXTRA) ==> {
    FloMathOps(R,LegacyFloatMap,PFn1,PFn2,Z,O,LO,HI,EPS,MN,ADD,SUB,MUL,DIV,NEG,ABS,
                 EQ,NE,LT,LE,GT,GE,MIN,MAX,FIN,INF,NAN,SIGN);
    RawType(x:%): R == (rep x) pretend R;
    raw(x:%): R == (rep x) pretend R;
    box(x:R): % == per(x pretend Rep);
    import from Boolean,SingleInteger,String,FixedFloatText;
    EXTRA(R);
    0: % == per Z();
    1: % == per O();
    min: % == per LO();
    max: % == per HI();
    epsilon: % == per EPS();
    minNormal: % == per MN();
    minSubnormal: % == per MUL(MN(),EPS());
    infinity: % == per DIV(O(),Z());
    nan: % == per DIV(Z(),Z());
    scan: String ->* % == PFn1(s,String,%,per scanAll(s));
    local scanAt(s: String,i: SingleInteger): (R,SingleInteger) == {
        (bits,next) := scanBits(s,i,p,emin,emax);
        (DECODE(bits),next);
    }
    local scanAll(s: String): R == {
        (x: R,i: SingleInteger) := scanAt(s,1);
        if i ~= #s+1 then error "float: unconsumed input";
        x;
    }
    float(l:Literal): % == per scanAll(string(l)$String);
    integer(l:Literal): % == per scanAll(string(l)$String);
    coerce: SingleInteger ->* % == PFn1(n,SingleInteger,%,{
        import { Int64ToFlo128: Int64$MachineNew -> Flo128$MachineNew; } from Builtin;
        per CONVERT(Int64ToFlo128(n pretend Int64$MachineNew));
    });
}
decode16(b: Bits128$MachineNew): Flo16$MachineNew == {
    import { Bits128__Trunc16: Bits128$MachineNew -> Bits16$MachineNew;
             Bits16__BitcastFlo16: Bits16$MachineNew -> Flo16$MachineNew; } from Builtin;
    Bits16__BitcastFlo16(Bits128__Trunc16 b);
}
decode32(b: Bits128$MachineNew): Flo32$MachineNew == {
    import { Bits128__Trunc32: Bits128$MachineNew -> Bits32$MachineNew;
             Bits32__BitcastFlo32: Bits32$MachineNew -> Flo32$MachineNew; } from Builtin;
    Bits32__BitcastFlo32(Bits128__Trunc32 b);
}
decode64(b: Bits128$MachineNew): Flo64$MachineNew == {
    import { Bits128__Trunc64: Bits128$MachineNew -> Bits64$MachineNew;
             Bits64__BitcastFlo64: Bits64$MachineNew -> Flo64$MachineNew; } from Builtin;
    Bits64__BitcastFlo64(Bits128__Trunc64 b);
}

convert16(x: Flo128$MachineNew): Flo16$MachineNew == {
    import { Flo128ToFlo16: Flo128$MachineNew -> Flo16$MachineNew; } from Builtin;
    Flo128ToFlo16(x);
}
convert32(x: Flo128$MachineNew): Flo32$MachineNew == {
    import { Flo128ToFlo32: Flo128$MachineNew -> Flo32$MachineNew; } from Builtin;
    Flo128ToFlo32(x);
}
convert64(x: Flo128$MachineNew): Flo64$MachineNew == {
    import { Flo128ToFlo64: Flo128$MachineNew -> Flo64$MachineNew; } from Builtin;
    Flo128ToFlo64(x);
}


Float16: FloatInterface(Flo16$MachineNew) == add FloatBody(Flo16$MachineNew,11,-14,15,
 Flo16__Zero,Flo16__One,Flo16__MinVal,Flo16__MaxVal,Flo16__Eps,Flo16__MinNorm,
 Flo16__Add,Flo16__Sub,Flo16__Mul,Flo16__Div,Flo16__Neg,Flo16__Abs,
 Flo16__EQ,Flo16__NE,Flo16__LT,Flo16__LE,Flo16__GT,Flo16__GE,Flo16__Min,Flo16__Max,
 Flo16__IsZero,Flo16__IsFinite,Flo16__IsInf,Flo16__IsNaN,Flo16__SignBit,decode16,convert16,NoFloatWiden);

-- Compiler-blocked across non-inlined calls. Retained for the frozen referrals;
-- Float16 is the supported floating domain in the current acceptance target.
Float32: FloatInterface(Flo32$MachineNew) with { coerce: Float16 ->* %; } == add FloatBody(Flo32$MachineNew,24,-126,127,
 SFlo0,SFlo1,Flo32__MinVal,SFloMax,SFloEpsilon,SFloMin,
 Flo32__Add,Flo32__Sub,Flo32__Mul,Flo32__Div,Flo32__Neg,Flo32__Abs,
 Flo32__EQ,Flo32__NE,Flo32__LT,Flo32__LE,Flo32__GT,Flo32__GE,Flo32__Min,Flo32__Max,
 Flo32__IsZero,Flo32__IsFinite,Flo32__IsInf,Flo32__IsNaN,Flo32__SignBit,decode32,convert32,FloatFrom16);

-- Compiler-blocked across non-inlined calls; optimized boxing also allocates.
Float64: FloatInterface(Flo64$MachineNew) with { coerce: Float32 ->* %; } == add FloatBody(Flo64$MachineNew,53,-1022,1023,
 DFlo0,DFlo1,Flo64__MinVal,DFloMax,DFloEpsilon,DFloMin,
 Flo64__Add,Flo64__Sub,Flo64__Mul,Flo64__Div,Flo64__Neg,Flo64__Abs,
 Flo64__EQ,Flo64__NE,Flo64__LT,Flo64__LE,Flo64__GT,Flo64__GE,Flo64__Min,Flo64__Max,
 Flo64__IsZero,Flo64__IsFinite,Flo64__IsInf,Flo64__IsNaN,Flo64__SignBit,decode64,convert64,FloatFrom32);
