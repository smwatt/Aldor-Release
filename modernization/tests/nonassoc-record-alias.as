#include "axllib"
macro SI == SInt$Machine;
Pair == Record(n:SI);
f(x:SI):SI == { import from Pair; r:Pair := [x]; alias:Pair := (r); alias.n; }
