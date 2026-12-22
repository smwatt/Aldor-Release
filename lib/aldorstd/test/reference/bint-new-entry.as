-- Experimental public NewInteger boundary; no legacy Integer representation.
#include "axllib"
#include "storage.as"
#library NewLib "new-integer.ao"
#library DA "digit-arithmetic.ao"
#library CM "classical-multiplication.ao"
#library CD "classical-division.ao"
import from NewLib,DA,CM,CD;
import from NewInteger,Int,Nat,Index,Digit,Boolean,SingleInteger,NewArray(Nat);
inline from NewInteger,Int,Nat,Index,Digit,NewArray(Nat);
export {
 l10NewParse:String->NewInteger;
 l10NewFormat:(NewInteger,SingleInteger)->String;
 l10NewWord:SingleInteger->NewInteger;
 l10NewToWord:NewInteger->Int;
 l10NewAdd:(NewInteger,NewInteger)->NewInteger;
 l10NewSub:(NewInteger,NewInteger)->NewInteger;
 l10NewMul:(NewInteger,NewInteger)->NewInteger;
 l10NewCmp:(NewInteger,NewInteger)->Int;
 l10NewLength:NewInteger->Nat;
 l10NewBit:(NewInteger,Nat)->Boolean;
 l10NewOp:(SingleInteger,NewInteger,NewInteger,NewInteger,Nat)->(NewInteger,NewInteger);
 l10Words:Nat->NewArray(Nat);
 l10Put:(NewArray(Nat),Nat,Nat)->();
 l10FromWords:(Boolean,Nat,NewArray(Nat))->NewInteger;
 l10DArray:Nat->NewArray(Digit);
 l10DPut:(NewArray(Digit),Index,Digit)->();
 l10DGet:(NewArray(Digit),Index)->Digit;
 l10RO:(NewArray(Digit),Index,Index)->DigitSpan;
 l10RW:(NewArray(Digit),Index,Index)->DigitSpanRW;
 l10SetAdd:(DigitSpanRW,DigitSpan,DigitSpan)->Digit;
 l10SetSub:(DigitSpanRW,DigitSpan,DigitSpan)->Digit;
 l10SetMul:(DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
 l10DivSize:(Nat,Nat)->Nat;
 l10Divide:(DigitSpanRW,DigitSpanRW,DigitSpan,DigitSpan,DigitSpanRW)->();
} to Foreign C;
l10NewParse(s:String):NewInteger==scan(s)$NewInteger;
l10NewFormat(x:NewInteger,b:SingleInteger):String==format(x,b)$NewInteger;
l10NewWord(x:SingleInteger):NewInteger==coerce(x pretend Int)$NewInteger;
l10NewToWord(x:NewInteger):Int==toInt(x)$NewInteger;
l10NewAdd(x:NewInteger,y:NewInteger):NewInteger==x+y;
l10NewSub(x:NewInteger,y:NewInteger):NewInteger==x-y;
l10NewMul(x:NewInteger,y:NewInteger):NewInteger==x*y;
l10NewCmp(x:NewInteger,y:NewInteger):Int==compare(x,y);
l10NewLength(x:NewInteger):Nat==bitLength x;
l10NewBit(x:NewInteger,k:Nat):Boolean==bit?(x,k);
l10Words(n:Nat):NewArray(Nat)==new(n);
l10Put(a:NewArray(Nat),i:Nat,d:Nat):()=={set!(a,coerce(i)$Index,d);}
l10FromWords(neg:Boolean,b:Nat,a:NewArray(Nat)):NewInteger==fromDigits(neg,b,a)$NewInteger;
import from NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,ClassicalMultiplication;
inline from NewArray(Digit),DigitSpan,DigitSpanRW,DigitArithmetic,ClassicalMultiplication;
ClassDiv==ClassicalDivision(ClassicalMultiplication);
inline from ClassDiv;
l10DArray(n:Nat):NewArray(Digit)==new(n);
l10DPut(a:NewArray(Digit),i:Index,v:Digit):()=={set!(a,i,v);}
l10DGet(a:NewArray(Digit),i:Index):Digit==elt(a,i);
l10RO(a:NewArray(Digit),i:Index,j:Index):DigitSpan==span(a,i,j);
l10RW(a:NewArray(Digit),i:Index,j:Index):DigitSpanRW==span(a,i,j);
l10SetAdd(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):Digit==setAdd!(r,x,y,0@Digit);
l10SetSub(r:DigitSpanRW,x:DigitSpan,y:DigitSpan):Digit==setSub!(r,x,y,0@Digit);
l10SetMul(r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==setMul!(r,x,y,w)$ClassicalMultiplication;
l10DivSize(nx:Nat,ny:Nat):Nat==workspaceSize(nx,ny)$ClassDiv;
l10Divide(q:DigitSpanRW,r:DigitSpanRW,x:DigitSpan,y:DigitSpan,w:DigitSpanRW):()==divide!(q,r,x,y,w)$ClassDiv;
local z:NewInteger:=0;
l10NewOp(op:SingleInteger,x:NewInteger,y:NewInteger,t:NewInteger,k:Nat):(NewInteger,NewInteger)=={
 r:NewInteger:=z;s:NewInteger:=z;
 if op=0 then r:=x+y;
 else if op=1 then r:=x-y;
 else if op=2 then r:=x*y;
 else if op=3 then r:=x quo y;
 else if op=4 then r:=x rem y;
 else if op=5 then (r,s):=divide(x,y);
 else if op=6 then r:=gcd(x,y);
 else if op=7 then r:=power(x,k);
 else if op=8 then r:=powMod(x,y,t);
 else if op=9 then r:=-x;
 else if op=10 then r:=x*y+t;
 else if op=11 then r:=shift(x,k pretend Int);
 else error "BInt comparison: unknown operation";
 (r,s);
}
