#include "aldorstd"
#library RangeGeneric "range-traversal.ao"
import from RangeGeneric,ClosedRange,Int,Integer,Natural,SingleInteger;
checks:SingleInteger:=0;
verify(ok:Bool):()=={free checks;if not ok then error "ClosedRange mismatch";checks:=checks+1;}
r:ClosedRange:=0..3;s:ClosedRange:=1..4;
verify(low r=0 and high r=3);verify(length r=4);verify(length s=4);verify(r~=s);
verify(contains?(r,0) and contains?(r,3));verify(not contains?(r,4));
e:ClosedRange:=3..0;verify(empty? e and length e=0);verify(low e=3 and high e=0);
verify(not contains?(e,1));
for i in generator e repeat verify(false);
n:Int:=0;for i in generator r repeat{verify(i=n);n:=n+1;}verify(n=4);
a:ClosedRange:=(-2)..1;verify(length a=4);n:=(-2);for i in generator a repeat{verify(i=n);n:=n+1;}
x:ClosedRange:=(max$Int)..(max$Int);n:=0;for i in generator x repeat{verify(i=max$Int);n:=n+1;}verify(n=1);
y:ClosedRange:=(min$Int)..(min$Int);n:=0;for i in generator y repeat{verify(i=min$Int);n:=n+1;}verify(n=1);
whole:ClosedRange:=(min$Int)..(max$Int);
expected:Integer:=coerce(max$Int)$Integer-coerce(min$Int)$Integer+1;
verify(coerce(length whole)$Natural=expected);verify(coerce(length whole)$Natural>coerce(max$Nat)$Integer);
verify(contains?(whole,min$Int) and contains?(whole,max$Int));
verify(count(r)$RangeTraversal(Int,ClosedRange)=length r);
verify(count(e)$RangeTraversal(Int,ClosedRange)=0);
verify(count(a)$RangeTraversal(Int,ClosedRange)=length a);
verify(count(x)$RangeTraversal(Int,ClosedRange)=1);
print<<"ClosedRange PASS="<<checks<<" FAIL=0 SKIP=0"<<newline;
