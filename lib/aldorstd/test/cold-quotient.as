#include "aldorstd"

#if ARITH_NATURAL
D ==> Natural;
#else
D ==> Integer;
#endif

import from D,Nat;
-- First public quotient/remainder before formatting; numerical entry/init
-- control only. This is not a first-use allocation assertion.
x:D:=coerce((max$Nat)@Nat)@D;
y:D:=coerce(7@Nat)@D;
q:D:=x quo y;
r:D:=x rem y;
print<<q<<newline;
print<<r<<newline;
print<<x<<newline;
print<<y<<newline;
