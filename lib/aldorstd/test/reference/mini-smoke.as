#include "axllib"
#library MiniCore "mini-core.ao"
import from MiniCore;
#library Mini "mini-bigint.ao"
import from Mini;
import from MachineNew, MiniBigInt, Digit, Index;
import MachineNewScalarOperations from Builtin;
import MachineNewReferenceOperations from Builtin;
import { StoForceGC: () -> (); } from Builtin;
import from SingleInteger;

z ==> NatW__Zero();
u ==> NatW__One();
two ==> NatW__Add(u,u);
small(n: SingleInteger): MiniBigInt == fromIntW(n pretend IntW);
check(ok: Bool): () == if not ok then error "MiniBigInt smoke";
digitIs(x: MiniBigInt, i: Index, d: NatW): () ==
    check(NatW__EQ(raw(getDigit(x,i))$Digit,d) pretend Bool);

-- Immediate arithmetic, promotion, long carry/borrow, mixed/heap products,
-- signed normalization, publication immutability and a forced collection.
a := small 6; b := small 7; c := a*b;
digitIs(c,0$Index,42@SingleInteger pretend NatW);
check(IsBoxIData(c pretend Box));
top := fromDoubleWord(z,NatW__MaxVal());
carry := top + small 1;
digitIs(carry,0$Index,z); digitIs(carry,1$Index,u);
borrow := carry + small(-1);
digitIs(borrow,0$Index,NatW__MaxVal());
mixed := top * small 2;
digitIs(mixed,0$Index,NatW__Sub(z,two)); digitIs(mixed,1$Index,u);
square := top*top;
digitIs(square,0$Index,u); digitIs(square,1$Index,NatW__Sub(z,two));
cancel := top + (top * small(-1));
check(nDigits(cancel) = 0$Index);
check(IsBoxIData(cancel pretend Box));
check(negative?(top * small(-1)));
StoForceGC();
digitIs(top,0$Index,NatW__MaxVal());
digitIs(square,1$Index,NatW__Sub(z,two));
-- The full two-word product must promote without recomputing multiplication.
power: SingleInteger := 1073741824;
large := small power;
promoted := large*large*small 2;
digitIs(promoted,0$Index,NatW__Mul(NatW__Mul(power pretend NatW,power pretend NatW),two));
check(BoolNot(IsBoxIData(promoted pretend Box)));
print << "PASS MiniBigInt: 16 checks; FAIL 0; SKIP 0" << newline;
