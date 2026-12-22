-- Standalone cold input-helper inlining control, not a numerical oracle.
#include "axllib"
#library Profile "intrinsic-scalars.ao"
import from Profile,Flo,Boolean;
if not (probeBits?(probeRead("0")$Flo,"0")$Flo) then error "cold input mismatch";
print<<"PASS cold scalar input"<<newline;
