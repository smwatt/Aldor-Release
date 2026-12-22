-- Minimal consumer for the L1.7 invariant Box constant referral.
-- Compile separately against the ordinary compiled public domain.
#include "axllib"
#library B "new-integer.ao"
#library S "fixed-integer.ao"
import from B,S;
import from NewInteger,Nat;
inline from NewInteger,Nat;
export {literalOne:(NewInteger,Nat)->NewInteger;
        cachedOne:(NewInteger,Nat)->NewInteger;} to Foreign C;
literalOne(x:NewInteger,n:Nat):NewInteger=={
 i:Nat:=0;while i<n repeat {x:=x+1;i:=i+1;}x;
}
cachedOne(x:NewInteger,n:Nat):NewInteger=={
 one:NewInteger:=1;i:Nat:=0;
 while i<n repeat {x:=x+one;i:=i+1;}x;
}
