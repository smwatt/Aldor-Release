-- Ordinary Aldor literals, public arrays, mathematical operations and a writer
-- that rejects every String emission (characters only, forward-only).
#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
import from BigLibrary;
import from NewInteger,NewNatural,Nat,Int,Index,NewArray(Nat),Boolean,SingleInteger,Character,String,TextWriter;
a:NewInteger:=2;
if a^10~=1024 then error "literal exponent resolution";
if power(a,10@Nat)~=1024 then error "native exponent";
if (0@NewInteger)^0~=1 then error "zero exponent";
nativeDigits:NewArray(Nat):=toDdigits((2@NewNatural)^64,0@Nat);
if length(nativeDigits)~=2@Nat or elt(nativeDigits,0@Index)~=0@Nat or elt(nativeDigits,1@Index)~=1@Nat then error "native radix";
plainDigits:NewArray(Nat):=toDdigits(42@NewNatural,10@Nat);
if length(plainDigits)~=2@Nat or elt(plainDigits,0@Index)~=2@Nat or elt(plainDigits,1@Index)~=4@Nat then error "actual radix, no grouping";
if fromDigits(10@Nat,plainDigits)$NewNatural~=42 then error "from actual radix";
value:NewNatural:=99999999999999999999999999999999999999;
groups:NewArray(Nat):=toDdigits(value,10000000000000000000@Nat);
if length(groups)~=2@Nat then error "radix exact logical length";
if elt(groups,0@Index)~=9999999999999999999@Nat or elt(groups,1@Index)~=9999999999999999999@Nat then error "decimal groups";
set!(groups,0@Index,0@Nat);
if value~=99999999999999999999999999999999999999 then error "output array aliases Integer";
signedDigits:NewArray(Nat):=new(2@Nat);
set!(signedDigits,0@Index,max@Nat);set!(signedDigits,1@Index,1@Nat);
if fromDigits(true,0@Nat,signedDigits)$NewInteger~= -((2@NewInteger)^65-1) then error "signed mathematical radix";
if fromDigits(true,10@Nat,new(0@Nat)@NewArray(Nat))$NewInteger~=0 then error "radix negative zero";
(g:NewInteger,s:NewInteger,t:NewInteger):=extendedGcd(240@NewInteger,46@NewInteger);
if g~=2 or g~=s*240+t*46 then error "Bezout witness";
if powMod(-3@NewInteger,7@NewInteger,11@NewInteger)~=2 then error "modular power";
if invMod(17@NewInteger,3120@NewInteger)~=2753 then error "inverse";
(exact?:Boolean,q:NewInteger):=nthRoot(-9@NewInteger,3@Nat);
if exact? or q~=-3 then error "negative floor root";
(root:NewInteger,remainder:NewInteger):=rootRem(-9@NewInteger,3@Nat);
if root~=-3 or remainder~=18 then error "root remainder";
if sqrt((2@NewNatural)^258)~=(2@NewNatural)^129 then error "square root";
if shiftDown(-9@NewInteger,1@Nat)~=-4 or arithmeticShiftDown(-9@NewInteger,1@Nat)~=-5 then error "shift conventions";
if ~(-2@NewInteger)~=1 or not bit?(-1@NewInteger,max@Nat) then error "two complement";
if clear(-1@NewInteger,127@Nat)~=-1-(2@NewInteger)^127 then error "clear signed bit";
if factorial(10@NewNatural)~=3628800 then error "factorial";
if lcm(-12@NewInteger,18@NewInteger)~=36 or exactQuotient(-36@NewInteger,6@NewInteger)~=-6 then error "exact arithmetic";
if not divides?(0@NewInteger,0@NewInteger) then error "zero divides zero";
-- Also exercises automatic recursive decimal INPUT at Q0/no-inline. The
-- ordinary recurrence control already exercises recursive output there.
longDecimal:NewNatural:=power(10@NewNatural,10001@Nat)+12345;
longText:String:=format(longDecimal)$NewNatural;
if #longText~=10002 or scan(longText)$NewNatural~=longDecimal then error "long decimal public round trip";
text:String:=new(2048,char 0);cursor:SingleInteger:=1;
emit(c:Character):()=={free cursor;text.cursor:=c;cursor:=cursor+1;}
reject(s:String,first:SingleInteger,limit:SingleInteger):SingleInteger==error "writer emitted a String";
stream:TextWriter:=writer(emit,reject);
big:NewInteger:= -((2@NewInteger)^259+19);
nat:NewNatural:=coerce(-big);
for radix in 2..36 repeat {
 cursor:=1;write!(stream,big,radix);text.cursor:=char 0;
 if text~=format(big,radix) then error "Integer stream";
 cursor:=1;write!(stream,nat,radix);text.cursor:=char 0;
 if text~=format(nat,radix) then error "Natural stream";
}
print<<"PASS public mathematics and character-only streams"<<newline;
