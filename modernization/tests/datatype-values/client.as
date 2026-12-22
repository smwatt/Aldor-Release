-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library WP "wide.ao"
#library VP "vprovider.ao"
#library VS "vscalar.ao"
macro W == Int128$WP;
import from WP, VP, VS, W, Bank, SingleInteger, Boolean;
import { Int128__MinVal: () -> Int128$MachineNew;
         Int128__MaxVal: () -> Int128$MachineNew; } from Builtin;
import { StoForceGC: () -> (); } from Builtin;
local checks: SingleInteger := 0;
verify(b: Boolean): () == {
        free checks;
        if not b then print << "DOMAIN-VALUES FAIL at " << checks << newline;
        assert(b);
        checks := checks + 1;
}
lo: W := fromRaw(Int128__MinVal());
hi: W := fromRaw(Int128__MaxVal());
verify(low$Bank = lo); verify(high$Bank = hi);
verify(getLow()$Bank = lo); verify(getHigh()$Bank = hi);
verify(initializations() = 1);
H == Holder(W, (): W +-> hi); I == Holder(SingleInteger, (): SingleInteger +-> -17);
import from H, I;
verify(value$H = hi); verify(getter()$H = hi);
verify(value$I = -17); verify(getter()$I = -17);
verify(globalWide = lo);
import from BoolValue, SignedValue, FloatValue, CharValue;
import {
        CharOrd: Char$Machine -> SInt$Machine;
        CharMax: () -> Char$Machine;
        HIntMin: () -> HInt$Machine;
        HIntToSInt: HInt$Machine -> SInt$Machine;
        SIntEQ: (SInt$Machine, SInt$Machine) -> Bool$Machine;
        DFlo1: () -> DFlo$Machine;
        DFloEQ: (DFlo$Machine, DFlo$Machine) -> Bool$Machine;
} from Builtin;
verify(test(raw(value$BoolValue)$BoolValue pretend Bool$MachineNew));
verify(test(SIntEQ(HIntToSInt(raw(value$SignedValue)$SignedValue),
                  HIntToSInt(HIntMin())) pretend Bool$MachineNew));
verify(test(DFloEQ(raw(value$FloatValue)$FloatValue, DFlo1()) pretend Bool$MachineNew));
verify(test(SIntEQ(CharOrd(raw(value$CharValue)$CharValue),
                  CharOrd(CharMax())) pretend Bool$MachineNew));
import from SelfValue;
import { Int128__EQ: (Int128$MachineNew, Int128$MachineNew) -> Bits1$MachineNew; } from Builtin;
import { test: Bool$MachineNew -> Boolean; } from MachineNew;
verify(test(Int128__EQ(raw(value$SelfValue), Int128__MaxVal()) pretend Bool$MachineNew));
verify(test(Int128__EQ(raw(make()$SelfValue), Int128__MaxVal()) pretend Bool$MachineNew));
R == Record(item: SingleInteger);
r: R := [7]; HR == Holder(R, (): R +-> r);
s: R := value$HR;
s.item := 19;
verify(r.item = 19);
macro F == SingleInteger -> SingleInteger;
f: F == (x: SingleInteger): SingleInteger +-> x + r.item;
HF == Holder(F, (): F +-> f);
recovered: F := value$HF;
verify(recovered(1) = 20);
for k in 1..3 repeat {
        StoForceGC();
        verify(low$Bank = lo); verify(high$Bank = hi);
        verify(value$H = hi); verify(getter()$H = hi);
        verify(r.item = 19); verify((value$HR).item = 19);
        verify(recovered(1) = 20); verify(initializations() = 1);
}
import from TextWriter, String, Character;
print << "DOMAIN-VALUES PASS checks=" << checks << newline;
