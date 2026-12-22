-- Native borrowed roots survive repeated nested C/Aldor crossings with GC.
#include "axllib"
import from SingleInteger,Boolean,Pointer,Array(SingleInteger);
import {StoForceGC:()->();} from Builtin;
import {pgc11Nested:(Pointer,Pointer,SingleInteger)->SingleInteger;} from Foreign C;
checks:SingleInteger:=0;
callback(n:SingleInteger):SingleInteger == {
    free checks;
    held:Array(SingleInteger):=new(3,n+41);
    result:SingleInteger:=if n=0 then {StoForceGC();0} else
        pgc11Nested(callback pretend Pointer,held pretend Pointer,n-1)+1;
    if held.1~=n+41 then error "borrowed Aldor array lost";
    checks:=checks+1;
    result;
}
for repeatCount in 1..4 repeat
    if callback(12)~=12 then error "nested callback result";
if checks~=52 then error "nested callback count";
print << "PGC1 FOREIGN PASS " << checks << newline;
