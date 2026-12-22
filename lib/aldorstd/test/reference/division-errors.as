#include "axllib"
#include "storage.as"
#library CD "classical-division.ao"
#library CM "classical-multiplication.ao"
import from CD,CM;
import from CommandLine,Array(String),String,SingleInteger,Nat,Int,Index,Digit,NewArray(Digit),DigitSpan,DigitSpanRW;
D==ClassicalDivision(ClassicalMultiplication);import from D;
args:=arguments$CommandLine;mode:String:=args.1;
if mode="overflow" then {
 n:=workspaceSize(max@Nat,2@Nat)$D;print<<"UNEXPECTED SUCCESS "<<format(n)$Nat<<newline;
}
else {
 x:NewArray(Digit):=new(2@Nat);y:NewArray(Digit):=new(2@Nat);
 q:NewArray(Digit):=new(1@Nat);r:NewArray(Digit):=new(2@Nat);w:NewArray(Digit):=new(3@Nat);
 set!(x,0@Index,0@Digit);set!(x,1@Index,coerce(3@Nat)$Digit);
 set!(y,0@Index,1@Digit);set!(y,1@Index,1@Digit);
 if mode="zero" then {set!(y,0@Index,0@Digit);set!(y,1@Index,0@Digit);}
 qLimit:Index:=if mode="quotient" then 0@Index else 1@Index;
 rLimit:Index:=if mode="remainder" then 1@Index else coerce(2@Nat)$Index;
 wLimit:Index:=if mode="workspace" then 0@Index else coerce(3@Nat)$Index;
 divide!(span(q,0@Index,qLimit)@DigitSpanRW,span(r,0@Index,rLimit)@DigitSpanRW,
 span(x)@DigitSpan,span(y)@DigitSpan,span(w,0@Index,wLimit)@DigitSpanRW)$D;
 print<<"UNEXPECTED SUCCESS"<<newline;
}
