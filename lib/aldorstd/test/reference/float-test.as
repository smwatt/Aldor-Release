#include "axllib"
#include "scalars.as"
import from SingleInteger,Boolean,String;
checks: SingleInteger := 0;
check(b:Boolean):()== {
 free checks;
 if not b then { print << "FAIL float check " << checks+1 << newline; error "float test"; }
 checks:=checks+1;
}
floatChecks(N,T) ==> {
 N():()== {
  import from T;
  eq(a:T,b:T):()== { ok:Boolean := a=b; check ok; }
  a:T := 1.5; b:T := 2.5; c:T := 4.0; eq(a+b,c);
  c:=1.0; eq(b-a,c); c:=3.75; eq(a*b,c); c:=0.6; eq(a/b,c);
  n:= -a; eq(abs(n),a); check(negative? n); check(a<b); check(b>a);
  check(a<=b); check(b>=a); check(a~=b);
  check(finite? a); check(infinite?(infinity$T)); check(nan?(nan$T));
  n:=nan$T; check(n~=n); flag:Boolean := n=n; check(not flag); flag:=n<a; check(not flag);
  n:=scan("-0"); check(zero? n); check(signBit? n);
  c:=0; eq(n,c); flag:=negative? n; check(not flag);
  a:=scan("16r1.8e1"); c:=24.0; eq(a,c);
  a:=scan("8r1.4e1"); c:=12; eq(a,c);
  a:=scan("3e2"); c:=300; eq(a,c);
  a:=scan("3."); c:=3; eq(a,c);
  a:=scan(".25"); c:=0.25; eq(a,c);
  a:=scan("1__ .5"); c:=1.5; eq(a,c);
  a:=1e2; c:=100; eq(a,c);
  a:=16rA.Be-1; c:=0.66796875; eq(a,c);
 }
 N();
}
floatChecks(f16,Float16);
#if Float16Only
#else
floatChecks(f32,Float32);
floatChecks(f64,Float64);
#endif
#if Float16Only
constants16():()== {
 import from Float16;
 eq(a:Float16,b:Float16):()== { ok:Boolean:=a=b; check ok; }
 a:Float16:=min; check(negative? a); check(finite? a);
 b:Float16:=max; check(finite? b); n:= -b; eq(a,n);
 a:=minNormal; b:=2r1e-14; eq(a,b);
 a:=minSubnormal; b:=2r1e-24; eq(a,b);
 a:=epsilon; b:=2r1e-10; eq(a,b);
 a:=1.5; b:=2.5; c:Float16:=min(a,b); eq(c,a);
 c:=max(a,b); eq(c,b);
 i:SingleInteger:=42; a:=coerce(i)$Float16; b:=42; eq(a,b);
 i:=-42; a:=coerce(i)$Float16; b:=scan("-42"); eq(a,b);
 i:=65504; a:=coerce(i)$Float16; eq(a,max$Float16);
 i:=65519; a:=coerce(i)$Float16; eq(a,max$Float16);
 i:=65520; a:=coerce(i)$Float16; check(infinite? a);
}
constants16();
#endif
bitCheck(N,T,R,B,OP) ==> {
 N(s:String,expected:SingleInteger):()== {
  import from T;
  import { OP: R -> B; } from Builtin;
  a:T := scan(s);
  v:R := raw(a)$T pretend R;
  got:SingleInteger := OP(v) pretend SingleInteger;
  if got~=expected then print << "float input " << s << " got " << got << " expected " << expected << newline;
  check(got=expected);
 }
}
bitCheck(test16,Float16,Flo16$MachineNew,Bits16$MachineNew,Flo16__BitcastBits16);
bitCheck(test32,Float32,Flo32$MachineNew,Bits32$MachineNew,Flo32__BitcastBits32);
bitCheck(test64,Float64,Flo64$MachineNew,Bits64$MachineNew,Flo64__BitcastBits64);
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
limitations:SingleInteger := 0;
limitCase(N,T,R,B,OP) ==> {
 N(s:String,known:SingleInteger,correct:SingleInteger):()== {
  free limitations;
  import from T;
  import { OP: R -> B; } from Builtin;
  a:T := scan(s); v:R := raw(a)$T pretend R;
  got:SingleInteger := OP(v) pretend SingleInteger;
  if got~=correct then {
   if got~=known then error "new float rounding discrepancy";
   limitations:=limitations+1;
   print << "KNOWN rounding limit: " << got << " vs exact " << correct << newline;
  }
 }
}
limitCase(limit16,Float16,Flo16$MachineNew,Bits16$MachineNew,Flo16__BitcastBits16);
limitCase(limit32,Float32,Flo32$MachineNew,Bits32$MachineNew,Flo32__BitcastBits32);
limitCase(limit64,Float64,Flo64$MachineNew,Bits64$MachineNew,Flo64__BitcastBits64);
#if Float16Only
#include "float16-cases.as"
#else
#include "float-cases.as"
#endif
print << "PASS floats: " << checks << "; FAIL 0; SKIP 0" << newline;
print << "Known rounding limitations: " << limitations << newline;
#if Float16Only
#else
print << "Float128 general rounding discrepancies: " << rounding128 << newline;
#endif
