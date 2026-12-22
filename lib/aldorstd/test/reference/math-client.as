-- Separately compiled client using ONLY public mathematical interfaces.
#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
import from BigLibrary;
import from NewInteger,NewNatural,Nat,Index,SingleInteger,Boolean,String,NewArray(Nat);
inline from NewInteger,NewNatural,Nat,NewArray(Nat);
export {
 mRun:(Nat,Boolean,NewInteger,NewInteger,NewInteger,Nat)->(NewInteger,NewInteger,NewInteger);
 mParse:String->NewInteger;mFormat:NewInteger->String;mHash:NewInteger->SingleInteger;
} to Foreign C;
mParse(s:String):NewInteger==scan(s)$NewInteger;
mFormat(x:NewInteger):String==format x;
mHash(x:NewInteger):SingleInteger==hash x;
mRun(op:Nat,natural?:Boolean,x:NewInteger,y:NewInteger,z:NewInteger,k:Nat):(NewInteger,NewInteger,NewInteger)=={
 if natural? then {
  a:NewNatural:=coerce x;b:NewNatural:=coerce y;c:NewNatural:=coerce z;
  nv:NewNatural:=0;nw:NewNatural:=0;nu:NewNatural:=0;
  if op=0 then nv:=a^b;
  else if op=1 then nv:=powMod(a,b,c);
  else if op=2 then { (g:NewNatural,s:NewInteger,t:NewInteger):=extendedGcd(a,b);return(coerce g,s,t); }
  else if op=3 then nv:=invMod(a,b);
  else if op=4 then (nv,nw):=sqrtRem a;
  else if op=5 then (nv,nw):=rootRem(a,k);
  else if op=6 then { (exact?:Boolean,nq:NewNatural):=nthRoot(a,k);nv:=nq;nw:=(if exact? then 1 else 0); }
  else if op=7 then nv:=lcm(a,b);
  else if op=8 then nv:=a /\ b;
  else if op=9 then nv:=a \/ b;
  else if op=10 then nv:=xor(a,b);
  else if op=12 then nv:=(if bit?(a,k) then 1 else 0);
  else if op=13 then nv:=set(a,k);
  else if op=14 then nv:=clear(a,k);
  else if op=15 then nv:=arithmeticShiftDown(a,k);
  else if op=17 then { (neg:Boolean,bytes:NewArray(Nat)):=serialize a;nv:=deserialize(neg,bytes);nw:=coerce(length bytes); }
  else if op=18 then nv:=exactQuotient(a,b);
  else if op=19 then nv:=(if divides?(a,b) then 1 else 0);
  else if op=20 then nv:=factorial a;
  else if op=21 then {nv:=next a;nw:=prev a;}
  else if op=22 then nv:=sqrt a;
  else if op=23 then nv:=power(a,k);
  else if op=24 then nv:=(if unit? a then 1 else 0);
  else if op=25 then {
   bytes:NewArray(Nat):=new(1@Nat);set!(bytes,0@Index,k);
   nv:=deserialize(y~=0@NewInteger,bytes);
  }
  else error "Unknown mathematical test operation";
  (coerce nv,coerce nw,coerce nu);
 }
 else {
  v:NewInteger:=0;w:NewInteger:=0;u:NewInteger:=0;
  if op=0 then v:=x^y;
  else if op=1 then v:=powMod(x,y,z);
  else if op=2 then return extendedGcd(x,y);
  else if op=3 then v:=invMod(x,y);
  else if op=4 then (v,w):=sqrtRem x;
  else if op=5 then (v,w):=rootRem(x,k);
  else if op=6 then { (exact?:Boolean,q:NewInteger):=nthRoot(x,k);v:=q;w:=(if exact? then 1 else 0); }
  else if op=7 then v:=lcm(x,y);
  else if op=8 then v:=x /\ y;
  else if op=9 then v:=x \/ y;
  else if op=10 then v:=xor(x,y);
  else if op=11 then v:=~x;
  else if op=12 then v:=(if bit?(x,k) then 1 else 0);
  else if op=13 then v:=set(x,k);
  else if op=14 then v:=clear(x,k);
  else if op=15 then v:=arithmeticShiftDown(x,k);
  else if op=17 then { (neg:Boolean,bytes:NewArray(Nat)):=serialize x;v:=deserialize(neg,bytes);w:=coerce(length bytes); }
  else if op=18 then v:=exactQuotient(x,y);
  else if op=19 then v:=(if divides?(x,y) then 1 else 0);
  else if op=20 then v:=factorial x;
  else if op=21 then {v:=next x;w:=prev x;}
  else if op=22 then v:=sqrt x;
  else if op=23 then v:=power(x,k);
  else if op=24 then v:=(if unit? x then 1 else 0);
  else if op=25 then {
   bytes:NewArray(Nat):=new(1@Nat);set!(bytes,0@Index,k);
   v:=deserialize(y~=0@NewInteger,bytes);
  }
  else error "Unknown mathematical test operation";
  (v,w,u);
 }
}
