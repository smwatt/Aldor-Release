#include "axllib"
import from Boolean;
verifyProbe(ok:Boolean):()=={if not ok then error "AS2.1 capability control mismatch";}
#library Profile "intrinsic-scalars.ao"
#library G "configured-domain.ao"
import from Profile,G,Int128;
f:(Int128,Int128)->Int128:=polynomial$Configured(Int128);
x:Int128:=probeRead("10000000000000000000000000000000000000000000000000000000000000000000000000000000001");
y:Int128:=probeRead("1");
verifyProbe(probeBits?(f(x,y),"100000000000000000000000000000000000000000000000000000000000000000000000000000000010"));
print<<"PASS configured"<<newline;
