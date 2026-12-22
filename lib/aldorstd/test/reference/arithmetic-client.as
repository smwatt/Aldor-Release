-- Public-only, independently compiled runtime-input client. The SAME functions
-- receive immediate, promoted, mixed and allocated inputs in the oracle.
#include "axllib"
#include "storage.as"
#library Big "new-integer.ao"
import from Big;
import from NewInteger,NewNatural,Int,Nat,Boolean;
inline from NewInteger,NewNatural,Int,Nat;
Client(T,ADD,SUB,MUL,CMP,QUO,REM,MOD,POLY,DIV) ==> {
 ADD(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x+y;i:=i+1;}x;}
 SUB(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x-y;i:=i+1;}x;}
 MUL(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x*y;i:=i+1;}x;}
 CMP(x:T,y:T,n:Nat):Int=={i:Nat:=0;result:Int:=0;while i<n repeat {result:=result+compare(x,y)$T;i:=i+1;}result;}
 QUO(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x quo y;i:=i+1;}x;}
 REM(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x rem y;i:=i+1;}x;}
 MOD(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x mod y;i:=i+1;}x;}
 DIV(x:T,y:T,n:Nat):T=={i:Nat:=0;while i<n repeat {(partQ:T,partR:T):=divide(x,y)$T;x:=partQ;i:=i+1;}x;}
 POLY(x:T,n:Nat):T=={i:Nat:=0;while i<n repeat {x:=x*x+x+1;i:=i+1;}x;}
}
export {
 iAdd:(NewInteger,NewInteger,Nat)->NewInteger;
 iSub:(NewInteger,NewInteger,Nat)->NewInteger;
 iMul:(NewInteger,NewInteger,Nat)->NewInteger;
 iCmp:(NewInteger,NewInteger,Nat)->Int;
 iQuo:(NewInteger,NewInteger,Nat)->NewInteger;
 iRem:(NewInteger,NewInteger,Nat)->NewInteger;
 iMod:(NewInteger,NewInteger,Nat)->NewInteger;
 iDivide:(NewInteger,NewInteger,Nat)->NewInteger;
 iPoly:(NewInteger,Nat)->NewInteger;
 nAdd:(NewNatural,NewNatural,Nat)->NewNatural;
 nSub:(NewNatural,NewNatural,Nat)->NewNatural;
 nMul:(NewNatural,NewNatural,Nat)->NewNatural;
 nCmp:(NewNatural,NewNatural,Nat)->Int;
 nQuo:(NewNatural,NewNatural,Nat)->NewNatural;
 nRem:(NewNatural,NewNatural,Nat)->NewNatural;
 nMod:(NewNatural,NewNatural,Nat)->NewNatural;
 nDivide:(NewNatural,NewNatural,Nat)->NewNatural;
 nPoly:(NewNatural,Nat)->NewNatural;
} to Foreign C;
Client(NewInteger,iAdd,iSub,iMul,iCmp,iQuo,iRem,iMod,iPoly,iDivide);
Client(NewNatural,nAdd,nSub,nMul,nCmp,nQuo,nRem,nMod,nPoly,nDivide);
