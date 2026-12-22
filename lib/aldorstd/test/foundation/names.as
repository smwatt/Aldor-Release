#include "aldorstd"
import from Bool,Boolean,Char,Character,SingleInteger;
foundationChecks:SingleInteger:=0;
verifyFoundation(ok:Bool):()=={free foundationChecks;if not ok then error "AS2.1 names mismatch";foundationChecks:=foundationChecks+1;}
flag:Bool:=true;
oldFlag:Boolean:=flag;
newFlag:Bool:=oldFlag;
verifyFoundation(newFlag);
-- The library name must not rewrite the qualified primitive identity.
primitiveFlag:Bool$MachineNew:=newFlag pretend Bool$MachineNew;
verifyFoundation(primitiveFlag pretend Bool);
c:Char:=char 0; oldChar:Character:=c; again:Char:=oldChar;
verifyFoundation(ord(again)=0);
import from Integer,Natural,Int,SInt,Nat,SNat,Flo16,Float16,Index,Digit,Array(Digit),Span(Digit),SpanWr(Digit),SpanRW(Digit);
a:Int:=17; verifyFoundation(a=17);
b:Nat:=19;verifyFoundation(b=19);
f:Flo16:=0;oldF:Float16:=f;verifyFoundation(zero? oldF);
-- Storage counts and digits use the full native Nat domain.
array:Array(Digit):=new(3@Nat);
for i in 0..2 repeat set!(array,coerce(i::Nat)$Index,0@Digit);
w:SpanWr(Digit):=span(array);oldW:SpanRW(Digit):=w;
set!(oldW,coerce(1@Nat)$Index,coerce(42@Nat)$Digit);
r:Span(Digit):=coerce(w);
verifyFoundation(elt(r,coerce(1@Nat)$Index)=coerce(42@Nat)$Digit);
verifyFoundation(start(w)=0@Index and limit(w)=coerce(3@Nat)$Index);
verifyFoundation(Integer has IntegerType);
verifyFoundation(Natural has NaturalType);
verifyFoundation(Int has IntegerType);
verifyFoundation(Nat has NaturalType);
forward(T:DataType with Arithmetic,x:T):T==x+x;
verifyFoundation(forward(Int,a)=34@Int);
verifyFoundation(forward(Nat,b)=38@Nat);
verifyFoundation(forward(Integer,12345678901234567890@Integer)=24691357802469135780@Integer);
verifyFoundation(forward(Natural,123@Natural)=246@Natural);
truths:SingleInteger:=0;
g:Generator(Bool):=generate { yield true; yield false; }
for b in g repeat if b then truths:=truths+1;
verifyFoundation(truths=1);
chars:SingleInteger:=0;
h:Generator(Char):=generate { yield char 0; yield char "A"; }
for c in h repeat chars:=chars+ord(c);
verifyFoundation(chars=65);
print<<"PASS foundation names "<<foundationChecks<<newline;
