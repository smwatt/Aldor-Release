-- Native64 Foreign C accesses stay observable even when the scalar sum is dead.
#include "axllib"
SI ==> SInt$Machine;
NW ==> Nat64$MachineNew;
import { observeVolatile: SI -> SI; volatileState: () -> SI; verifyVolatile: () -> (); } from Foreign C;
import { Nat64__Add: (NW, NW) -> NW; SInt1: () -> SI;
         SIntPlus: (SI, SI) -> SI; SIntTimes: (SI, SI) -> SI;
         SIntEQ: (SI, SI) -> Bool$Machine; Halt: SI -> (); } from Builtin;
one: SI := SInt1(); two: SI := SIntPlus(one, one);
ten: SI := SIntPlus(SIntTimes(two, SIntPlus(two,two)),two);
unused: NW := Nat64__Add(observeVolatile(one) pretend NW,
                         observeVolatile(two) pretend NW);
if not (SIntEQ(volatileState(),SIntPlus(ten,two)) pretend Boolean) then Halt(one);
verifyVolatile();
