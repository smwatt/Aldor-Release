-- Private representation/policy experiment controls, separate from public client.
#include "axllib"
#include "storage.as"
#include "integer-rep.as"
#library BigLib "new-integer.ao"
#library BigCore "integer-core.ao"
import from BigLib,BigCore;
import from Nat,Int,Index,Digit,NewArray(Digit),Boolean,SingleInteger,NewInteger;
inline from Nat,Int,Index,Digit,NewArray(Digit);
export {
 bigMode:(NewInteger,NewInteger,Nat)->NewInteger;
 bigCapacity:NewInteger->Nat; bigUsed:NewInteger->Nat;
 bigIsSmall:NewInteger->Boolean;
 bigPolicy:(Nat,Nat)->Boolean;
 bigTestModes:(Nat,Nat)->();
 bigMultiplyPolicy:(Nat,Nat)->Nat;
 bigDividePolicy:(Nat,Nat,Boolean)->Nat;
 bigValid:NewInteger->Boolean;
} to Foreign C;
bigMode(x:NewInteger,y:NewInteger,m:Nat):NewInteger==productMode(x pretend BValue,y pretend BValue,m)$IntegerCore pretend NewInteger;
bigCapacity(x:NewInteger):Nat=={(c,u,n):=representation(x pretend BValue)$IntegerCore;c;}
bigUsed(x:NewInteger):Nat=={(c,u,n):=representation(x pretend BValue)$IntegerCore;u;}
bigIsSmall(x:NewInteger):Boolean==IsBoxIData(x pretend BValue) pretend Boolean;
bigPolicy(x:Nat,y:Nat):Boolean==usesKaratsuba(x,y)$IntegerCore;
bigTestModes(m:Nat,d:Nat):()==setAlgorithmTestModes!(m,d)$IntegerCore;
bigMultiplyPolicy(x:Nat,y:Nat):Nat==multiplicationAlgorithm(x,y)$IntegerCore;
bigDividePolicy(x:Nat,y:Nat,r:Boolean):Nat==divisionAlgorithm(x,y,r)$IntegerCore;

bigValid(x:NewInteger):Boolean=={
 b:=x pretend BValue;if IsBoxIData(b) pretend Boolean then return true;
 a:=UnboxGar(b) pretend NewArray(Digit);h:=coerce(elt(a,0@Index))$Digit;
 base:Nat:=4294967296@SingleInteger pretend Nat;c:=h quo base;u:Nat:=(h rem base) quo (1@Nat+1);neg:=h rem (1@Nat+1)=1;
 if c+1~=length(a) or u=0 or u>c then return false;
 if elt(a,coerce(u)$Index)=0@Digit then return false;
 i:=u+1;while i<=c repeat {if elt(a,coerce(i)$Index)~=0@Digit then return false;i:=i+1;}
 if u=1 then {
  d:=coerce(elt(a,1@Index))$Digit;
  if d<=((max$Int)@Int pretend Nat)+(if neg then 1@Nat else 0@Nat) then {
   v:=if neg then 0@Nat-d else d;(candidate,ok):=TryBoxIData(v pretend BWord);
   if ok pretend Boolean then return false;
  }
 }
 true;
}

-- Prepared-loop measurement only; ordinary clients use public gcd.
export {gPrepared:(NewArray(Digit),Nat,NewArray(Digit),Nat,NewArray(Digit),NewArray(Digit))->(NewArray(Digit),Nat);} to Foreign C;
gPrepared(a:NewArray(Digit),na:Nat,b:NewArray(Digit),nb:Nat,r:NewArray(Digit),w:NewArray(Digit)):(NewArray(Digit),Nat)==gcdPrepared!(a,na,b,nb,r,w)$IntegerCore;
