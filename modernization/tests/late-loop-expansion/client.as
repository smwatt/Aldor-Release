#include "axllib"
#include "aldorstd-internal/storage.as"
#library ProbeLib "probe.ao"
import from ProbeLib;
import from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,Probe;
inline from Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,Probe;
export {
 recordProbe:(NewArray(Digit),Nat)->Nat;
 probeNew:Nat->NewArray(Digit);
 probeGet:(NewArray(Digit),Nat)->Nat;
 probePut:(NewArray(Digit),Nat,Nat)->();
 capturedProbe:(NewArray(Digit),NewArray(Digit),Nat)->Nat;
 lateProbe:NewArray(Digit)->Nat;
 numeralProbe:()->Nat;
 callProbe:NewArray(Digit)->Nat;
} to Foreign C;
probeNew(n:Nat):NewArray(Digit) == new(n);
probeGet(a:NewArray(Digit),i:Nat):Nat == coerce(elt(a,coerce(i)$Index))$Digit;
probePut(a:NewArray(Digit),i:Nat,v:Nat):() == set!(a,coerce(i)$Index,coerce(v)$Digit);
capturedProbe(a:NewArray(Digit),b:NewArray(Digit),n:Nat):Nat == foldValue(elt(a,0@Index),b,n);
lateProbe(a:NewArray(Digit)):Nat == lateValue(elt(a,0@Index),a);
numeralProbe():Nat == 17@Nat+64@Nat;
callProbe(a:NewArray(Digit)):Nat == callValue(elt(a,0@Index),a);
recordProbe(a:NewArray(Digit),n:Nat):Nat == {
 bump!(a,n);bump!(a,n);bump!(a,n);bump!(a,n);
 sum(span(a,0@Index,coerce(n)$Index));
}
