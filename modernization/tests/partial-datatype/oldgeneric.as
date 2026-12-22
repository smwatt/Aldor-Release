-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library PC "partial.ao"
import { StoForceGC: () -> (); } from Builtin;
roundTrip(T:Type,x:T):T == {
    import from (Partial$PC)(T);
    p:(Partial$PC)(T):=coerce x;
    StoForceGC();
    retract p;
}
import from SingleInteger,Integer,Boolean;
if roundTrip(SingleInteger,-17) ~= -17 then error "PARTIAL-OLD-GENERIC small value";
large:Integer:=123456789012345678901234567890;
if roundTrip(Integer,large) ~= large then error "PARTIAL-OLD-GENERIC reference value";
macro P==(Partial$PC)(SingleInteger);
macro PP==(Partial$PC)(P);
import from P,PP;
p:P:=coerce(-23);
if retract(roundTrip(P,p)) ~= -23 then error "PARTIAL-OLD-GENERIC nested value";
if not failed?(roundTrip(P,failed$P)) then error "PARTIAL-OLD-GENERIC nested failure";
import from TextWriter,String,Character;
print << "PARTIAL-OLD-GENERIC PASS" << newline;
