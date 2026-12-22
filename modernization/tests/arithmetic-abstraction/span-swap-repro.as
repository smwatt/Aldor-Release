-- Minimal local-view scalar-replacement comparison. No multiplication involved.
#include "axllib"
#include "aldorstd-internal/storage.as"
import from Nat,Digit,Index,NewArray(Digit),DigitSpan,SingleInteger;
inline from Nat,Digit,Index,NewArray(Digit),DigitSpan;
local pair(x:DigitSpan,y:DigitSpan):Digit=={
 a:=coerce(elt(x,start x))$Digit;b:=coerce(elt(y,start y))$Digit;
 coerce(a*(37@SingleInteger pretend Nat)+b)$Digit;
}
local swapping(x:DigitSpan,y:DigitSpan):Digit=={
 if length(x)>length(y) then {tmp:=x;x:=y;y:=tmp;}
 pair(x,y);
}
export {
 spanSwap:(NewArray(Digit),NewArray(Digit))->Digit;
 spanBranch:(NewArray(Digit),NewArray(Digit))->Digit;
} to Foreign C;
spanSwap(a:NewArray(Digit),b:NewArray(Digit)):Digit==swapping(span(a),span(b));
spanBranch(a:NewArray(Digit),b:NewArray(Digit)):Digit=={
 x:DigitSpan:=span(a);y:DigitSpan:=span(b);
 if length(x)>length(y) then pair(y,x) else pair(x,y);
}
