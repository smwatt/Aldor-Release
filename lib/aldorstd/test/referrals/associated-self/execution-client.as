#include "axllib"
#library SelfProvider "self-provider.ao"
#library Reader "reader.ao"
import from SelfProvider,Reader,SingleInteger,String;
verify(ok:Boolean):()=={if not ok then error "Associated self value failure";}
V == Value(SingleInteger,42@SingleInteger);
B == Builder$V;
b:B := sample$B;
x:V := get(b)$B;
y:V := readResult(SingleInteger,V,B,b);
-- Observe the provider's known Rep only after checked nominal assignments.
-- No cast substitutes for the getter's required enclosing result type.
verify((x pretend SingleInteger) = 42);
verify((y pretend SingleInteger) = 42);
seed:String == "retained";
SV == Value(String,seed);
SB == Builder$SV;
sb:SB := sample$SB;
sx:SV := get(sb)$SB;
sy:SV := readResult(String,SV,SB,sb);
verify((sx pretend String) = seed);
verify((sy pretend String) = seed);
print << "Associated self values PASS=4 FAIL=0 SKIP=0" << newline;
