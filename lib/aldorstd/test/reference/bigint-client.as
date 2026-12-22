-- Separately compiled ordinary clients: only public Integer/Natural operations.
#include "axllib"
#include "storage.as"
#library BigLib "new-integer.ao"
#library Producer "bigint-producer.ao"
import from BigLib,Producer;
import from NewInteger,NewNatural,Int,Nat,Digit,Index,Boolean,SingleInteger,String;
inline from NewInteger,NewNatural,Int,Nat,Digit,Index;
export {
 bigParse:String->NewInteger; natParse:String->NewNatural;
 bigFormat:(NewInteger,SingleInteger)->String;
 natFormat:(NewNatural,SingleInteger)->String;
 bigAdd:(NewInteger,NewInteger)->NewInteger;
 bigSub:(NewInteger,NewInteger)->NewInteger;
 bigMul:(NewInteger,NewInteger)->NewInteger;
 natAdd:(NewNatural,NewNatural)->NewNatural;
 natSub:(NewNatural,NewNatural)->NewNatural;
 natMul:(NewNatural,NewNatural)->NewNatural;
 bigCmp:(NewInteger,NewInteger)->Int;
 natCmp:(NewNatural,NewNatural)->Int;
 bigNeg:NewInteger->NewInteger; bigAbs:NewInteger->NewInteger;
 bigQ:(NewInteger,Digit)->NewInteger; bigR:(NewInteger,Digit)->NewInteger;
 bigUp:(NewInteger,Nat)->NewInteger; bigDown:(NewInteger,Nat)->NewInteger;
 bigBits:NewInteger->Nat; bigRadix:(NewInteger,Index,Nat)->Digit;
 bigSigned:Int->NewInteger; bigUnsigned:Nat->NewInteger;
 bigToSigned:NewInteger->Int; bigToUnsigned:NewInteger->Nat;
 bigNatural:NewInteger->NewNatural; natInteger:NewNatural->NewInteger;
 bigPosition:(String,SingleInteger)->SingleInteger;
 bigAtValue:(String,SingleInteger)->NewInteger;
 bigPoly:(NewInteger,Nat)->NewInteger;
 bigImmediate:(Int,Nat)->NewInteger;
 bigLiterals:()->Boolean;
 bigProduced:Nat->NewInteger;
 bigDivisionWitness:(NewInteger,Digit)->NewInteger;
 bigShift:(NewInteger,Int)->NewInteger;
 bigCompareLoop:(NewInteger,NewInteger,Nat)->Int;
} to Foreign C;
bigParse(s:String):NewInteger==scan(s)$NewInteger;
natParse(s:String):NewNatural==scan(s)$NewNatural;
bigFormat(x:NewInteger,r:SingleInteger):String==format(x,r);
natFormat(x:NewNatural,r:SingleInteger):String==format(x,r);
bigAdd(x:NewInteger,y:NewInteger):NewInteger==x+y;
bigSub(x:NewInteger,y:NewInteger):NewInteger==x-y;
bigMul(x:NewInteger,y:NewInteger):NewInteger==x*y;
natAdd(x:NewNatural,y:NewNatural):NewNatural==x+y;
natSub(x:NewNatural,y:NewNatural):NewNatural==x-y;
natMul(x:NewNatural,y:NewNatural):NewNatural==x*y;
bigCmp(x:NewInteger,y:NewInteger):Int==compare(x,y);
natCmp(x:NewNatural,y:NewNatural):Int==compare(x,y);
bigNeg(x:NewInteger):NewInteger== -x;
bigAbs(x:NewInteger):NewInteger==abs x;
bigQ(x:NewInteger,d:Digit):NewInteger==x quo d;
bigR(x:NewInteger,d:Digit):NewInteger==x rem d;
bigUp(x:NewInteger,k:Nat):NewInteger==shiftUp(x,k);
bigDown(x:NewInteger,k:Nat):NewInteger==shiftDown(x,k);
bigBits(x:NewInteger):Nat==bitLength x;
bigRadix(x:NewInteger,p:Index,w:Nat):Digit==radixDigit(x,p,w);
bigSigned(x:Int):NewInteger==coerce x;
bigUnsigned(x:Nat):NewInteger==coerce x;
bigToSigned(x:NewInteger):Int==toInt x;
bigToUnsigned(x:NewInteger):Nat==toNat x;
bigNatural(x:NewInteger):NewNatural==coerce x;
natInteger(x:NewNatural):NewInteger==coerce x;
bigPosition(s:String,p:SingleInteger):SingleInteger=={(v:NewInteger,n:SingleInteger):=scan(s,p);n;}
bigPoly(x:NewInteger,n:Nat):NewInteger=={
 i:Nat:=0;while i<n repeat {x:=x*x+x+1;i:=i+1;}x;
}
bigImmediate(seed:Int,n:Nat):NewInteger=={
 x:NewInteger:=coerce seed;one:NewInteger:=1;i:Nat:=0;
 while i<n repeat {x:=(x+one)*one-one;i:=i+1;}x;
}
bigLiterals():Boolean=={
 a:NewInteger:=1234567890123456789012345678901234567890;
 b:NewInteger:=16r123456789ABCDEF0123456789ABCDEF;
 c:NewNatural:=8r777777777777777777777777777777777;
 a=scan("1234567890123456789012345678901234567890")$NewInteger and
 b=scan("16r123456789ABCDEF0123456789ABCDEF")$NewInteger and
 c=scan("8r777777777777777777777777777777777")$NewNatural;
}

bigProduced(n:Nat):NewInteger=={x:=signed(n)$BigProducer;y:NewInteger:=coerce(natural(n)$BigProducer);x*y-x;}

bigDivisionWitness(x:NewInteger,d:Digit):NewInteger=={(q:NewInteger,r:NewInteger):=divide(x,d);q*coerce(coerce(d)$Digit)@NewInteger+r;}
bigShift(x:NewInteger,k:Int):NewInteger==shift(x,k);

bigCompareLoop(x:NewInteger,y:NewInteger,n:Nat):Int=={total:Int:=0;i:Nat:=0;while i<n repeat {total:=total+compare(x,y);i:=i+1;}total;}

bigAtValue(s:String,p:SingleInteger):NewInteger=={(v:NewInteger,n:SingleInteger):=scan(s,p);v;}

export {
 bigQuo:(NewInteger,NewInteger)->NewInteger;bigRem:(NewInteger,NewInteger)->NewInteger;
 bigMod:(NewInteger,NewInteger)->NewInteger;bigGcd:(NewInteger,NewInteger)->NewInteger;
 bigDivideQ:(NewInteger,NewInteger)->NewInteger;bigDivideR:(NewInteger,NewInteger)->NewInteger;
 natQuo:(NewNatural,NewNatural)->NewNatural;natRem:(NewNatural,NewNatural)->NewNatural;
 natMod:(NewNatural,NewNatural)->NewNatural;natGcd:(NewNatural,NewNatural)->NewNatural;
} to Foreign C;
bigQuo(x:NewInteger,y:NewInteger):NewInteger==x quo y;
bigRem(x:NewInteger,y:NewInteger):NewInteger==x rem y;
bigMod(x:NewInteger,y:NewInteger):NewInteger==x mod y;
bigGcd(x:NewInteger,y:NewInteger):NewInteger==gcd(x,y);
bigDivideQ(x:NewInteger,y:NewInteger):NewInteger=={(q:NewInteger,r:NewInteger):=divide(x,y);q;}
bigDivideR(x:NewInteger,y:NewInteger):NewInteger=={(q:NewInteger,r:NewInteger):=divide(x,y);r;}
natQuo(x:NewNatural,y:NewNatural):NewNatural==x quo y;
natRem(x:NewNatural,y:NewNatural):NewNatural==x rem y;
natMod(x:NewNatural,y:NewNatural):NewNatural==x mod y;
natGcd(x:NewNatural,y:NewNatural):NewNatural==gcd(x,y);
