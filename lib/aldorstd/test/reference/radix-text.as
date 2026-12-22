-- Public positional scanning and formatting, separately compiled from providers.
#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
#library CoreLibrary "integer-core.ao"
import from BigLibrary,CoreLibrary;
import from NewInteger,NewNatural,Nat,SingleInteger,Boolean,String;
import from Index,NewArray(Nat);
inline from NewInteger,NewNatural;
export {
 tMode:Nat->();
 tParse:(Boolean,String,SingleInteger)->(NewInteger,SingleInteger);
 tFormat:(Boolean,NewInteger,SingleInteger)->String;
 tGrouped:(Nat,Nat)->NewInteger;
 tOutputCount:(Nat,Nat)->Nat;
} to Foreign C;
-- Test-only control; ordinary clients do not see algorithm-selection exports.
tMode(mode:Nat):()==setRadixTestModes!(mode,mode)$IntegerCore;
-- Nonmaximal-power public inverse controls, without a private representation.
tGrouped(groups:Nat,base:Nat):NewInteger=={
 digits:NewArray(Nat):=new groups;i:Nat:=0;
 while i<groups repeat {set!(digits,coerce(i)$Index,base-1);i:=i+1;}
 fromDigits(base,digits)$NewInteger;
}
tOutputCount(words:Nat,radix:Nat):Nat=={
 import {SizeOfWord:()->SingleInteger;} from Builtin;
 width:Nat:=(SizeOfWord() pretend Nat)*(8@SingleInteger pretend Nat);
 value:NewInteger:=shiftUp(1@NewInteger,(words-1)*width)+7;
 length(toDdigits(value,radix)$NewInteger);
}
tParse(natural?:Boolean,text:String,position:SingleInteger):(NewInteger,SingleInteger)=={
 if natural? then {
  (n:NewNatural,next:SingleInteger):=scan(text,position)$NewNatural;
  (coerce(n)@NewInteger,next);
 }
 else scan(text,position)$NewInteger;
}
tFormat(natural?:Boolean,x:NewInteger,radix:SingleInteger):String=={
 if natural? then format(coerce(x)@NewNatural,radix)$NewNatural
 else format(x,radix)$NewInteger;
}
