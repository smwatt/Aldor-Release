-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"

BoolValue: DataType with { value: %; raw: % -> Bool$Machine; } == add {
        Rep == Bool$Machine;
        import { BoolTrue: () -> Rep; } from Builtin;
        value: % == per BoolTrue();
        raw(x: %): Rep == rep x;
}

SignedValue: DataType with { value: %; raw: % -> HInt$Machine; } == add {
        Rep == HInt$Machine;
        import { HIntMin: () -> Rep; } from Builtin;
        value: % == per HIntMin();
        raw(x: %): Rep == rep x;
}

FloatValue: DataType with { value: %; raw: % -> DFlo$Machine; } == add {
        Rep == DFlo$Machine;
        import { DFlo1: () -> Rep; } from Builtin;
        value: % == per DFlo1();
        raw(x: %): Rep == rep x;
}

CharValue: DataType with { value: %; raw: % -> Char$Machine; } == add {
        Rep == Char$Machine;
        import { CharMax: () -> Rep; } from Builtin;
        value: % == per CharMax();
        raw(x: %): Rep == rep x;
}
