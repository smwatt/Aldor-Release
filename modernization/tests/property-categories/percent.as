#include "axllib"
import from SingleInteger;
define P(T:Type,op:(T,T)->T):Category == with;
define Arithmetic:Category == with { +:(%,%)->%; coerce:SingleInteger->%; value:%->SingleInteger; P(%,+); }
D:Arithmetic == add {
 Rep==SingleInteger; import from Rep;
 coerce(n:SingleInteger):%==per n;
 value(x:%):SingleInteger==rep x;
 (x:%)+(y:%):%==per(rep x+rep y);
}
import from D;
needs(U:P(D,+$D)):SingleInteger==42;
print << needs(D) << newline;
