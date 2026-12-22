-- Build 42.1: DomainFun preparation must return its callable second stage.
#include "axllib"
SI ==> SInt$Machine;
import { SInt1: () -> SI; SIntPlus: (SI, SI) -> SI;
         SIntTimes: (SI, SI) -> SI; } from Builtin;
ExtensionWitnessCategory: Category == with { first: () -> (); }
ExtensionWitnessDomain: ExtensionWitnessCategory == add { first(): () == {}; }
extend ExtensionWitnessDomain: with { second: () -> (); } == add {
    second(): () == {};
}
import from ExtensionWitnessDomain;
first(); second(); first(); second();
export probe: () -> SI to Foreign C;
probe(): SI == {
    first(); second();
    one := SInt1(); two := SIntPlus(one, one);
    three := SIntPlus(two, one); seven := SIntPlus(SIntTimes(two, three), one);
    SIntTimes(SIntTimes(two, three), seven);
}
