-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
-- B46-P3: reduced from unchanged SciGMark be1deedef2ae GCD case Es/3.
-- The field/GCD definitions below preserve the original mathematical source.
-- Repetition exposes a live temporary array lost by native pointer displacement.
-- Expected monic coefficients come from the independent Python field oracle.
#include "axllib"
-- Canonical Integer carriers cross the C ABI as signed encodings of uint64.
-- No decimal strings, global modulus cache, or arbitrary-precision products.
import {
 sgModularPrime:SingleInteger->SingleInteger;
 sgModularOp:(SingleInteger,SingleInteger,SingleInteger,SingleInteger)->SingleInteger;
} from Foreign C;
define NativeZmod(p:Integer):with {
 validPrime:()->Boolean;encode:Integer->SingleInteger;decode:SingleInteger->Integer;
 sumWord:(Integer,Integer)->Integer;subtract:(Integer,Integer)->Integer;
 multiply:(Integer,Integer)->Integer;power:(Integer,Integer)->Integer;inverse:Integer->Integer;
 reduce:(Integer,Integer)->Integer;parameter:SingleInteger->Integer;
} == add {
 import from Integer,SingleInteger;
 encode(v:Integer):SingleInteger == {
  if v<0 or v>=18446744073709551616 then error "uint64 range";
  (if v>=9223372036854775808 then v-18446744073709551616 else v)::SingleInteger;
 }
 decode(v:SingleInteger):Integer == {x:Integer:=v::Integer;if x<0 then x+18446744073709551616 else x;}
 validPrime():Boolean == {if p<2 or p>=18446744073709551616 then false else sgModularPrime(encode(p))=1;}
 call(code:SingleInteger,a:Integer,b:Integer):Integer == decode(sgModularOp(encode(p),code,encode(a),encode(b)));
 check(a:Integer):() == {if a<0 or a>=p then error "noncanonical residue";}
 sumWord(a:Integer,b:Integer):Integer == {check(a);check(b);call(1,a,b);}
 subtract(a:Integer,b:Integer):Integer == {check(a);check(b);call(2,a,b);}
 multiply(a:Integer,b:Integer):Integer == {check(a);check(b);call(3,a,b);}
 power(a:Integer,e:Integer):Integer == {check(a);call(4,a,e);}
 inverse(a:Integer):Integer == {check(a);if a=0 then error "inverse of zero";call(5,a,0);}
 reduce(hi:Integer,lo:Integer):Integer == call(6,hi,lo);
 parameter(code:SingleInteger):Integer == call(code,0,0);
}
define RingOps: Category == BasicType with {zero:%;plus:(%,%)->%;times:(%,%)->%;}

define RingDifferenceOps: Category == RingOps with {minus:(%,%)->%;}

define ExactRingOps: Category == RingOps with {isZero:%->Boolean;}

define ExactFieldOps: Category == Join(ExactRingOps,RingDifferenceOps) with {one:%;minus:(%,%)->%;inverse:%->%;}

define ExtensionFieldOps:Category == ExactFieldOps with {
  fromExternal:Array Integer->%;
  external:%->Array Integer;
  minus:(%,%)->%;inverse:%->%;isZero:%->Boolean;
}
define ConcreteExtension(p:Integer):ExtensionFieldOps == add {
  Rep==Array Integer;
  import from Rep,SingleInteger,Integer;
  if p~=211 and p~=281474976710339 then error "uncertified extension";
  normalize(x:Integer):Integer == {v:=x rem p;if v<0 then v+p else v;}
  zero:% == per(new(5,0)$Array(Integer));
  makeUnit():% == {local unityCoefficients:Array Integer:=new(5,0)$Array(Integer);unityCoefficients.1:=1;per unityCoefficients;}
  one:% == makeUnit();
  sample:% == zero;
  (writer:TextWriter) << (a:%):TextWriter == {import from TextWriter,Array Integer;writer << external(a);}
  fromExternal(a:Array Integer):% == {if #a~=5 then error "extension degree";v:Array Integer:=new(5,0)$Array(Integer);for i:SingleInteger in 1..5 repeat {if a.i<0 or a.i>=p then error "noncanonical coefficient";v.i:=a.i;}per v;}
  external(a:%):Array Integer == {v:Array Integer:=new(5,0)$Array(Integer);for i:SingleInteger in 1..5 repeat v.i:=rep(a).i;v;}
  plus(a:%,b:%):% == {v:Array Integer:=new(5,0)$Array(Integer);for i:SingleInteger in 1..5 repeat v.i:=sumWord(rep(a).i,rep(b).i)$NativeZmod(p);per v;}
  minus(a:%,b:%):% == {v:Array Integer:=new(5,0)$Array(Integer);for i:SingleInteger in 1..5 repeat v.i:=subtract(rep(a).i,rep(b).i)$NativeZmod(p);per v;}
  times(a:%,b:%):% == {
    t:Array Integer:=new(9,0)$Array(Integer);
    for i:SingleInteger in 1..5 repeat for j:SingleInteger in 1..5 repeat t.(i+j-1):=sumWord(t.(i+j-1),multiply(rep(a).i,rep(b).j)$NativeZmod(p))$NativeZmod(p);
    for i:SingleInteger in 9..6 by -1 repeat {t.(i-4):=sumWord(t.(i-4),t.i)$NativeZmod(p);t.(i-5):=subtract(t.(i-5),t.i)$NativeZmod(p);}
    v:Array Integer:=new(5,0)$Array(Integer);for i:SingleInteger in 1..5 repeat v.i:=t.i;per v;
  }
  isZero(a:%):Boolean == {for i:SingleInteger in 1..5 repeat if rep(a).i~=0 then return false;true;}
  (a:%)=(b:%):Boolean == {for i:SingleInteger in 1..5 repeat if rep(a).i~=rep(b).i then return false;true;}
  inverse(a:%):% == {if isZero(a) then error "inverse of zero";n:Integer:=p^5-2;b:=a;v:Array Integer:=new(5,0)$Array(Integer);v.1:=1;result:%:=fromExternal(v);while n>0 repeat {if n rem 2=1 then result:=times(result,b);b:=times(b,b);n:=n quo 2;}result;}
}
define EuclideanPolynomial(R:RingOps):with {
 construct:Array R->%;copy:%->%;coefficients:%->Array R;
} == add {
 Rep==Array R;import from Rep,SingleInteger,R;
 construct(v:Array R):% == {a:Array R:=new(#v,zero$R)$Array(R);for i:SingleInteger in 1..#v repeat a.i:=v.i;per a;}
 copy(a:%):% == construct(rep(a));coefficients(a:%):Array R == rep(a);
}
define PolynomialGcdExtensionSpecial(p:Integer):with {
 run:(EuclideanPolynomial(ConcreteExtension(p)),EuclideanPolynomial(ConcreteExtension(p)))->EuclideanPolynomial(ConcreteExtension(p));
} == add {
 R==ConcreteExtension(p);P==EuclideanPolynomial(R);import from R,P,Array R,SingleInteger;
 trim(v:Array R):Array R == {n:= #v;while n>0 repeat {if not (isZero(v.n)$R) then break;n:=n-1;}a:Array R:=new(n,zero$R)$Array(R);for i:SingleInteger in 1..n repeat a.i:=v.i;a;}
 run(lhs:P,rhs:P):P == {
  a:=trim(coefficients(lhs));b:=trim(coefficients(rhs));
  while #b>0 repeat {
   remainder:=a;
   if #a>= #b then {
    work:Array R:=new(#a,zero$R)$Array(R);for i:SingleInteger in 1..#a repeat work.i:=a.i;
    inv:R:=inverse(b.(#b))$R;remainder:=work;
    while #remainder>= #b and #remainder>0 repeat {
     shift:= #remainder- #b;scale:R:=times(remainder.(#remainder),inv)$R;
     for i:SingleInteger in 1..#b repeat remainder.(shift+i):=minus(remainder.(shift+i),times(scale,b.i)$R)$R;
     remainder:=trim(remainder);
    }
   }
   a:=b;b:=remainder;
  }
  if #a>0 then {inv:R:=inverse(a.(#a))$R;for i:SingleInteger in 1..#a repeat a.i:=times(a.i,inv)$R;}
  construct(a)$P;
 }
}
import from Integer, SingleInteger, String, TextWriter;
import {sgGcdRootPass:()->();} from Foreign C;
main():()=={
R==ConcreteExtension(211); P==EuclideanPolynomial(R);
import from R,P,Array R,Array Integer;
vec(a:Integer,b:Integer,c:Integer,d:Integer,e:Integer):Array Integer == [a,b,c,d,e];
makeA():P == {
 a:Array R:=new(5,zero$R)$Array(R);
 a.1:=fromExternal(vec(109,183,74,26,73))$R;
 a.2:=fromExternal(vec(164,104,126,203,48))$R;
 a.3:=fromExternal(vec(132,55,146,31,131))$R;
 a.4:=fromExternal(vec(59,145,146,156,77))$R;
 a.5:=fromExternal(vec(70,90,208,150,2))$R;
 construct(a)$P;
}
makeB():P == {
 a:Array R:=new(5,zero$R)$Array(R);
 a.1:=fromExternal(vec(34,133,22,92,171))$R;
 a.2:=fromExternal(vec(31,173,16,126,51))$R;
 a.3:=fromExternal(vec(89,141,64,5,128))$R;
 a.4:=fromExternal(vec(78,37,144,157,105))$R;
 a.5:=fromExternal(vec(33,9,158,147,181))$R;
 construct(a)$P;
}
a:P:=makeA();b:P:=makeB();
for iteration:SingleInteger in 1..500 repeat {
 g:P:=run(copy(a)$P,copy(b)$P)$PolynomialGcdExtensionSpecial(211);
 if #coefficients(g)~=3 then error "wrong degree";
 for j:SingleInteger in 1..3 repeat {
  v:Array Integer:=external((coefficients(g)).j)$R;
  want:Array Integer:=if j=1 then vec(179,143,153,37,24) else if j=2 then vec(101,51,43,197,74) else vec(1,0,0,0,0);
  for k:SingleInteger in 1..5 repeat if v.k~=want.k then error "wrong gcd";
 }
}
sgGcdRootPass();
}
main();
