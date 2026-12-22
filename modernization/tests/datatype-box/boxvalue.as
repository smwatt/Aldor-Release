-- Compiler-internal carrier witness; not a library container interface.
#include "axllib"
BoxValue: DataType with {
    fromInt: SingleInteger -> %;
    toInt: % -> SingleInteger;
} == add {
    Rep == Box$MachineNew;
    import { BoxInt32: Int32$MachineNew -> Rep;
             UnboxInt32: Rep -> Int32$MachineNew;
             Int32ToInt64: Int32$MachineNew -> Int64$MachineNew; } from Builtin;
    fromInt(x: SingleInteger): % == per BoxInt32(x pretend Int32$MachineNew);
    toInt(x: %): SingleInteger == Int32ToInt64(UnboxInt32(rep x)) pretend SingleInteger;
}
