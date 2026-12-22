-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
-- Source export/import boundary, independent of Generic's public constructor.
#include "axllib"
#library WP "wide.ao"
#library VC "vcategory.ao"
import from WP, VC;
macro W == Int128$WP;
import { Int128__MinVal: () -> Int128$MachineNew;
         Int128__MaxVal: () -> Int128$MachineNew; } from Builtin;
import from SingleInteger;
local visits: SingleInteger := 0;
nextHigh(): W == { free visits; visits := visits + 1; fromRaw(Int128__MaxVal()); }
initializations(): SingleInteger == visits;
Bank: with { low: W; high: W; getLow: () -> W; getHigh: () -> W; } == add {
        low: W == fromRaw(Int128__MinVal());
        high: W == nextHigh();
        getLow(): W == low;
        getHigh(): W == high;
}
Holder(T: DataType, sample: () -> T): with { ValueType T; getter: () -> T; } == add {
        value: T == sample();
        getter(): T == value;
}
SelfValue: DataType with { value: %; make: () -> %; raw: % -> Int128$MachineNew; } == add {
        Rep == Int128$MachineNew;
        import { Int128__MaxVal: () -> Rep; } from Builtin;
        value: % == per Int128__MaxVal();
        make(): % == value;
        raw(x: %): Rep == rep x;
}
-- Library globals retain their native storage protocol.
globalWide: W == fromRaw(Int128__MinVal());
