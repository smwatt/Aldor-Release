-- Separately compiled client using only public Integer/Natural conversion.
#include "axllib"
#include "storage.as"
#library BigLibrary "new-integer.ao"
import from BigLibrary;
import from NewInteger,NewNatural,Nat,Index,NewArray(Nat),Boolean,String,SingleInteger;
inline from NewInteger,NewNatural,Nat,Index,NewArray(Nat);
export {
 pOutput:(Boolean,NewInteger,Nat)->NewArray(Nat);
 pInput:(Boolean,Nat,NewArray(Nat))->NewInteger;
 pParse:String->NewInteger;pFormat:NewInteger->String;
 pArray:Nat->NewArray(Nat);pPut:(NewArray(Nat),Index,Nat)->Nat;
 pGet:(NewArray(Nat),Index)->Nat;pLength:NewArray(Nat)->Nat;
} to Foreign C;
pOutput(n:Boolean,x:NewInteger,d:Nat):NewArray(Nat)=={
 if n then toDdigits(coerce(x)@NewNatural,d)$NewNatural else toDdigits(x,d)$NewInteger;
}
pInput(n:Boolean,d:Nat,a:NewArray(Nat)):NewInteger=={
 if n then coerce(fromDigits(d,a)$NewNatural)@NewInteger else fromDigits(d,a)$NewInteger;
}
pParse(s:String):NewInteger==scan(s)$NewInteger;
pFormat(x:NewInteger):String==format(x)$NewInteger;
pArray(n:Nat):NewArray(Nat)==new n;
pPut(a:NewArray(Nat),i:Index,d:Nat):Nat==set!(a,i,d);
pGet(a:NewArray(Nat),i:Index):Nat==elt(a,i);
pLength(a:NewArray(Nat)):Nat==length a;
