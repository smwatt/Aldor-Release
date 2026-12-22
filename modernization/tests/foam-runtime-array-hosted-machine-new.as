-- Build 42.1: a real MachineNew client with category/string registration.
-- Nat64 has Bits64 storage but retains its distinct semantic builtin identity.
#include "axllib"
SI ==> Nat64$MachineNew;
import { Nat64__One: () -> SI; Nat64__Add: (SI, SI) -> SI;
         Nat64__Mul: (SI, SI) -> SI; } from Builtin;
Tiny: with { value: () -> SI; } == add {
    value(): SI == {
        one := Nat64__One(); two := Nat64__Add(one, one);
        three := Nat64__Add(two, one);
        seven := Nat64__Add(Nat64__Mul(two, three), one);
        Nat64__Mul(Nat64__Mul(two, three), seven);
    }
}
export probe: () -> SI to Foreign C;
probe(): SI == value()$Tiny;
