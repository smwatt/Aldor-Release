-- Actual historical public AxlLib operations, independently compiled.
#include "axllib"
import from Integer,SingleInteger,Boolean;
export {
 l10OldWord:SingleInteger->Integer;
 l10OldToWord:Integer->SingleInteger;
 l10OldParse:String->Integer;
 l10OldFormat:Integer->String;
 l10OldAdd:(Integer,Integer)->Integer;
 l10OldSub:(Integer,Integer)->Integer;
 l10OldMul:(Integer,Integer)->Integer;
 l10OldCmp:(Integer,Integer)->SingleInteger;
 l10OldBit:(Integer,SingleInteger)->Boolean;
 l10OldLength:Integer->SingleInteger;
 l10OldOp:(SingleInteger,Integer,Integer,Integer,SingleInteger)->(Integer,Integer);
} to Foreign C;
l10OldWord(x:SingleInteger):Integer==coerce(x)$Integer;
l10OldToWord(x:Integer):SingleInteger==retract(x)$Integer;
l10OldParse(s:String):Integer==integer(s pretend Literal)$Integer;
import {formatBInt:BBInt->String;} from Foreign;
l10OldFormat(x:Integer):String==formatBInt(x pretend BBInt);
l10OldAdd(x:Integer,y:Integer):Integer==x+y;
l10OldSub(x:Integer,y:Integer):Integer==x-y;
l10OldMul(x:Integer,y:Integer):Integer==x*y;
l10OldCmp(x:Integer,y:Integer):SingleInteger==if x<y then -1 else if x>y then 1 else 0;
l10OldBit(x:Integer,k:SingleInteger):Boolean==bit(x,k);
l10OldLength(x:Integer):SingleInteger==length(x);
local z:Integer:=0;
l10OldOp(op:SingleInteger,x:Integer,y:Integer,t:Integer,k:SingleInteger):(Integer,Integer)=={
 r:Integer:=z;s:Integer:=z;
 if op=0 then r:=x+y;
 else if op=1 then r:=x-y;
 else if op=2 then r:=x*y;
 else if op=3 then r:=x quo y;
 else if op=4 then r:=x rem y;
 else if op=5 then (r,s):=divide(x,y);
 else if op=6 then r:=gcd(x,y);
 else if op=7 then r:=x^y;
 else if op=9 then r:=-x;
 else if op=10 then r:=x*y+t;
 else if op=11 then r:=shift(x,k);
 else error "Unknown historical public operation";
 (r,s);
}
