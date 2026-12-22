#include "axllib"
#include "storage.as"
#include "integer-rep.as"
#library Core "integer-core.ao"
#library Big "new-integer.ao"
#library FloatLib "integer-float.ao"
#library Compat "bint-compatibility.ao"
import from Core,Big,FloatLib,Compat;
import from NewInteger,IntegerCore,IntegerFloat,Int,Nat,Boolean,SingleInteger;
inline from NewInteger,Int,Nat;
export {
 l11CompatOp:(Int,BValue,BValue,BValue,Int)->(BValue,BValue);
 l11CompatInfo:(Int,BValue,Int)->Int;
 l11ScanDecimal:(String,Int)->(BValue,Int);
 l11Hold:BValue->(()->BValue);
 l11Load:(()->BValue)->BValue;
 l11KeepGlobal:BValue->();
 l11GetGlobal:()->BValue;
 l11Groups:Nat->NewArray(Nat);
 l11GroupPut:(NewArray(Nat),Nat,Nat)->();
 l11FromGroups:(NewArray(Nat),Boolean)->BValue;
 l11FromU16:(Boolean,Arr$MachineNew,Nat)->BValue;
 l11U16Length:BValue->Nat;
 l11WriteU16:(Arr$MachineNew,Nat,BValue)->(Boolean,Nat);
 l11Word:Int->BValue;
 l11Format:BValue->String;
 l11Parse:String->BValue;
 l11Add:(BValue,BValue)->BValue;
 l11Sub:(BValue,BValue)->BValue;
 l11Mul:(BValue,BValue)->BValue;
 l11Compare:(BValue,BValue)->Int;
 l11Divide:(BValue,BValue)->(BValue,BValue);
 l11FromBits:(Nat,Boolean,Int)->BValue;
 l11ToBits:(BValue,Boolean,Int)->Nat;
 l11MantissaBits:(Nat,Boolean)->BValue;
 l11ExponentBits:(Nat,Boolean)->BValue;
 l11SFloTruncate:Flo32$MachineNew ->* BValue;
 l11DFloTruncate:Flo64$MachineNew ->* BValue;
 l11SFloRound:(Flo32$MachineNew,IntW$MachineNew)->* BValue;
 l11DFloRound:(Flo64$MachineNew,IntW$MachineNew)->* BValue;
 l11ToSFlo:BValue ->* Flo32$MachineNew;
 l11ToDFlo:BValue ->* Flo64$MachineNew;
} to Foreign C;
l11FromU16(neg:Boolean,a:Arr$MachineNew,n:Nat):BValue==fromU16(neg,a,n)$IntegerCore;
l11U16Length(x:BValue):Nat==u16Length(x)$IntegerCore;
l11WriteU16(a:Arr$MachineNew,n:Nat,x:BValue):(Boolean,Nat)==writeU16!(a,n,x)$IntegerCore;
l11Word(x:Int):BValue==fromSigned(x)$IntegerCore;
l11Format(x:BValue):String==format(x,10@SingleInteger)$IntegerCore;
l11Parse(s:String):BValue==scan(s)$NewInteger pretend BValue;
l11Add(x:BValue,y:BValue):BValue==((x pretend NewInteger)+(y pretend NewInteger)) pretend BValue;
l11Sub(x:BValue,y:BValue):BValue==((x pretend NewInteger)-(y pretend NewInteger)) pretend BValue;
l11Mul(x:BValue,y:BValue):BValue==((x pretend NewInteger)*(y pretend NewInteger)) pretend BValue;
l11Compare(x:BValue,y:BValue):Int==compare(x pretend NewInteger,y pretend NewInteger)$NewInteger;
l11Divide(x:BValue,y:BValue):(BValue,BValue)=={(q,r):=divide(x pretend NewInteger,y pretend NewInteger)$NewInteger;(q pretend BValue,r pretend BValue);}
l11FromBits(x:Nat,wide:Boolean,m:Int):BValue==fromBits(x,wide,m)$IntegerFloat;
l11ToBits(x:BValue,wide:Boolean,m:Int):Nat==toBits(x,wide,m)$IntegerFloat;
l11MantissaBits(x:Nat,wide:Boolean):BValue==mantissaBits(x,wide)$IntegerFloat;
l11ExponentBits(x:Nat,wide:Boolean):BValue==exponentBits(x,wide)$IntegerFloat;
raw(x:BValue):BValue==x;box(x:BValue):BValue==x;
raw(x:Flo32$MachineNew):Flo32$MachineNew==x;box(x:Flo32$MachineNew):Flo32$MachineNew==x;
raw(x:Flo64$MachineNew):Flo64$MachineNew==x;box(x:Flo64$MachineNew):Flo64$MachineNew==x;
raw(x:IntW$MachineNew):IntW$MachineNew==x;box(x:IntW$MachineNew):IntW$MachineNew==x;
import {Flo32__BitcastBits32:Flo32$MachineNew->Bits32$MachineNew;
        Flo64__BitcastBits64:Flo64$MachineNew->Bits64$MachineNew;
        Bits32__BitcastFlo32:Bits32$MachineNew->Flo32$MachineNew;
        Bits64__BitcastFlo64:Bits64$MachineNew->Flo64$MachineNew;} from Builtin;
l11SFloTruncate(x:Flo32$MachineNew):* BValue==fromBits(Flo32__BitcastBits32(x) pretend Nat,false,0@Int)$IntegerFloat;
l11DFloTruncate(x:Flo64$MachineNew):* BValue==fromBits(Flo64__BitcastBits64(x) pretend Nat,true,0@Int)$IntegerFloat;
l11SFloRound(x:Flo32$MachineNew,m:IntW$MachineNew):* BValue==fromBits(Flo32__BitcastBits32(x) pretend Nat,false,m pretend Int)$IntegerFloat;
l11DFloRound(x:Flo64$MachineNew,m:IntW$MachineNew):* BValue==fromBits(Flo64__BitcastBits64(x) pretend Nat,true,m pretend Int)$IntegerFloat;
l11ToSFlo(x:BValue):* Flo32$MachineNew==Bits32__BitcastFlo32(toBits(x,false,5@SingleInteger pretend Int)$IntegerFloat pretend Bits32$MachineNew);
l11ToDFlo(x:BValue):* Flo64$MachineNew==Bits64__BitcastFlo64(toBits(x,true,5@SingleInteger pretend Int)$IntegerFloat pretend Bits64$MachineNew);

l11CompatOp(op:Int,x:BValue,y:BValue,z:BValue,k:Int):(BValue,BValue)=={
 zero:=fromSigned(0@Int)$IntegerCore;
 if op=0 then (negate(x)$IntegerCore,zero);
 else if op=1 then (l11Sub(x,fromSigned(1@Int)$IntegerCore),zero);
 else if op=2 then (l11Add(x,fromSigned(1@Int)$IntegerCore),zero);
 else if op=3 then (timesPlus(x,y,z)$BIntCompatibility,zero);
 else if op=4 then (quotient(x,y)$IntegerCore,zero);
 else if op=5 then (remainder(x,y)$IntegerCore,zero);
 else if op=6 then (modulus(x,y)$IntegerCore,zero);
 else if op=7 then divide(x,y)$IntegerCore;
 else if op=8 then (gcd(x,y)$IntegerCore,zero);
 else if op=9 then (power(x,k)$BIntCompatibility,zero);
 else if op=10 then (power(x,y)$BIntCompatibility,zero);
 else if op=11 then (powerMod(x,y,z)$BIntCompatibility,zero);
 else if op=12 then (shiftMagnitude(x,k)$BIntCompatibility,zero);
 else if op=13 then (shiftRem(x,k)$BIntCompatibility,zero);
 else error "BInt compatibility: invalid test operation";
}
l11CompatInfo(op:Int,x:BValue,k:Int):Int=={
 if op=0 then (if isSingle?(x)$BIntCompatibility then 1@Int else 0@Int);
 else if op=1 then length(x)$BIntCompatibility pretend Int;
 else if op=2 then (if bit?(x,k)$BIntCompatibility then 1@Int else 0@Int);
 else if op=3 then lowSInt(x)$BIntCompatibility;
 else toSInt(x)$BIntCompatibility;
}
l11ScanDecimal(s:String,k:Int):(BValue,Int)==scanDecimal(s,k)$BIntCompatibility;
l11Hold(x:BValue):()->BValue=={():BValue +-> x;}
l11Load(f:()->BValue):BValue==f();
local kept:BValue:=fromSigned(0@Int)$IntegerCore;
l11KeepGlobal(x:BValue):()=={free kept;kept:=x;}
l11GetGlobal():BValue==kept;


import from NewArray(Nat);
inline from NewArray(Nat),Index;
l11Groups(n:Nat):NewArray(Nat)==new(n);
l11GroupPut(a:NewArray(Nat),i:Nat,v:Nat):()=={set!(a,coerce(i)$Index,v);}
l11FromGroups(a:NewArray(Nat),neg:Boolean):BValue==fromDigits(65536@SingleInteger pretend Nat,a,neg)$IntegerCore;
