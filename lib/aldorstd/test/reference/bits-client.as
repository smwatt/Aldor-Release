#include "axllib"
#include "storage.as"
#library Big "new-integer.ao"
#library DA "digit-arithmetic.ao"
import from Big,DA;
import from NewInteger,NewNatural,Nat,Int,Index,Digit,DigitSpan,NewArray(Digit),DigitArithmetic;
inline from NewInteger,NewNatural,Nat,Int,Index,Digit,DigitSpan,NewArray(Digit),DigitArithmetic;
export {
 l11IntegerBits:(NewInteger,Nat,Nat)->Nat;
 l11NaturalBits:(NewNatural,Nat,Nat)->Nat;
 l11BitsArray:Nat->NewArray(Digit);
 l11BitsPut:(NewArray(Digit),Nat,Nat)->();
 l11BitsSpan:(NewArray(Digit),Nat,Nat)->DigitSpan;
 l11IncomingBits:(DigitSpan,Nat,Nat)->Nat;
 l11LocalBits:(NewArray(Digit),Nat,Nat,Nat,Nat)->Nat;
}to Foreign C;
l11IntegerBits(x:NewInteger,first:Nat,n:Nat):Nat==bits(x,first,n);
l11NaturalBits(x:NewNatural,first:Nat,n:Nat):Nat==bits(x,first,n);
l11BitsArray(n:Nat):NewArray(Digit)==new(n);
l11BitsPut(a:NewArray(Digit),i:Nat,v:Nat):()=={set!(a,coerce(i)$Index,coerce(v)$Digit);}
l11BitsSpan(a:NewArray(Digit),first:Nat,last:Nat):DigitSpan==span(a,coerce(first)$Index,coerce(last)$Index);
l11IncomingBits(x:DigitSpan,first:Nat,n:Nat):Nat==bits(x,first,n);
l11LocalBits(a:NewArray(Digit),first:Nat,last:Nat,bitStart:Nat,n:Nat):Nat==bits(span(a,coerce(first)$Index,coerce(last)$Index),bitStart,n);
