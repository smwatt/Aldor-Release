#include "aldorstd"

#if ARITH_NATURAL
D ==> Natural;
#else
D ==> Integer;
#endif

import from D,Nat;
-- Native construction calls no public Integer/Natural addition. These are
-- this process's first two public sums, reaching the one-word and multiword
-- paths before formatting or another numerical comparison.
x:D:=coerce((max$Nat)@Nat)@D;
y:D:=coerce((max$Nat)@Nat)@D;
u:D:=x+y;
v:D:=u+x;
print<<u<<newline;
print<<v<<newline;
print<<x<<newline;
print<<y<<newline;
