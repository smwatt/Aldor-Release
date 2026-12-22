-- Build 42: the same category/string registration path without requiring
-- a separately initialized SingleInteger library for literal conversion.
#include "axllib"
SI ==> SInt$Machine;
import { SInt1: () -> SI; SIntPlus: (SI, SI) -> SI;
         SIntTimes: (SI, SI) -> SI; } from Builtin;
Tiny: with { value: () -> SI; } == add {
    value(): SI == {
        one := SInt1(); two := SIntPlus(one, one);
        three := SIntPlus(two, one); seven := SIntPlus(SIntTimes(two, three), one);
        SIntTimes(SIntTimes(two, three), seven);
    }
}
export probe: () -> SI to Foreign C;
probe(): SI == value()$Tiny;
