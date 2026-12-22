#include "pack3.as"




idSI(x:SI):* SI == x;
idDF(x:DF):* DF == x;
import from SI, DF, WGS84Position;
assert(applyPacked(SI,idSI,min$SI) = min$SI);
assert(applyPacked(SI,idSI,max$SI) = max$SI);
assert(applyPacked(SI,idSI,-4294967297) = -4294967297);
assert(applyPacked(SI,idSI,4294967297) = 4294967297);
assert(applyPacked(SI,increment,-1) = 0);
assert(applyPacked(SI,increment,max$SI-1) = max$SI);
assert(applyPacked(DF,idDF,1.0000000000000002) = 1.0000000000000002);
bp := new(43.4723,-80.5449,334.0);
bq := applyPacked(WGS84Position,raise10,bp);
assert(latitude(bq)=latitude(bp)); assert(longitude(bq)=longitude(bp));
assert(altitude(bq)=344.0); assert(altitude(bp)=334.0);
