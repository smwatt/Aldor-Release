-- A packed user-domain method result is incorrectly requested as Word by
-- the caller, despite the producer's native SFlo packed result signature.
#include "axllib"
#include "scalars.as"
import from Float32,SingleInteger;
import { Flo32__BitcastBits32: Flo32$MachineNew -> Bits32$MachineNew; } from Builtin;
a:Float32:=1.5; b:Float32:=2.5;
c:Float32:=a+b;
bits:SingleInteger:=Flo32__BitcastBits32(c pretend Flo32$MachineNew) pretend SingleInteger;
if bits~=1082130432 then error "packed domain floating result lost";
print << "PASS packed floating method result" << newline;
