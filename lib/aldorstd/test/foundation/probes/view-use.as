#include "axllib"
#library Fixed "fixed-integer.ao"
#library Positions "index-digit.ao"
#library Arrays "new-array.ao"
#library Views "span.ao"
#library Aliases "view-alias.ao"
import from Fixed,Positions,Arrays,Views,Aliases;
import from SNat,Digit,Index,NewArray(Digit),SpanWr(Digit),SpanRW(Digit),Boolean;
a:NewArray(Digit):=new(1@SNat);set!(a,0@Index,0@Digit);
v:SpanWr(Digit):=span(a);w:SpanRW(Digit):=v;
if elt(w,0@Index)~=0@Digit then error "view alias mismatch";
print<<"PASS view alias"<<newline;
