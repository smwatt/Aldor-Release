#include "aldorstd"
plus16(x:Flo16$AldorStd,y:Flo16$AldorStd):Flo16$AldorStd=={import from Flo16$AldorStd;x+y;}
triple16(x:Flo16$AldorStd):Flo16$AldorStd=={import from Flo16$AldorStd;(x+x)+x;}
plus32(x:Flo32$AldorStd,y:Flo32$AldorStd):Flo32$AldorStd=={import from Flo32$AldorStd;x+y;}
triple32(x:Flo32$AldorStd):Flo32$AldorStd=={import from Flo32$AldorStd;(x+x)+x;}
plus64(x:Flo64$AldorStd,y:Flo64$AldorStd):Flo64$AldorStd=={import from Flo64$AldorStd;x+y;}
triple64(x:Flo64$AldorStd):Flo64$AldorStd=={import from Flo64$AldorStd;(x+x)+x;}
-- CLIENT
#include "aldorstd"
import from SingleInteger,Boolean,String,TextWriter;
local checks:SingleInteger:=0;
verify(ok:Boolean):()=={
 free checks;
 if not ok then {
#if FORCE_FALSE
  if checks=24 then error "Packed forced verification failure";
#endif
  error "Packed embedding verification failure";
 }
 checks:=checks+1;
}
local test16():()=={
 R==Flo16$AldorStd; import from R;
 x:R:=1.5;
 verify(x=x);
 verify(plus16(x,x)=3.0);
 verify(triple16(x)=4.5);
 verify(-x=-1.5);
 verify(coerce(2@SingleInteger)=2.0);
 verify(signBit?(-0.0));
 verify(nan?(nan$R));
 verify(infinite?(infinity$R));
}
test16();
local test32():()=={
 R==Flo32$AldorStd; import from R;
 x:R:=1.5;
 verify(x=x);
 verify(plus32(x,x)=3.0);
 verify(triple32(x)=4.5);
 verify(-x=-1.5);
 verify(coerce(2@SingleInteger)=2.0);
 verify(signBit?(-0.0));
 verify(nan?(nan$R));
 verify(infinite?(infinity$R));
}
test32();
local test64():()=={
 R==Flo64$AldorStd; import from R;
 x:R:=1.5;
 verify(x=x);
 verify(plus64(x,x)=3.0);
 verify(triple64(x)=4.5);
 verify(-x=-1.5);
 verify(coerce(2@SingleInteger)=2.0);
 verify(signBit?(-0.0));
 verify(nan?(nan$R));
 verify(infinite?(infinity$R));
}
test64();
#if FORCE_FALSE
verify(false);
#endif
print << "PACKED EMBEDDINGS PASS=" << checks << " FAIL=0 SKIP=0" << newline;
