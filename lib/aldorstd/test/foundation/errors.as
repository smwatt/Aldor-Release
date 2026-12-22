#include "axllib"
#library FoundationNames "foundation-names.ao"
#library MathTypes "math-types.ao"
#library Profile "intrinsic-scalars.ao"
#library GenericCode "generic.ao"
#library NativeCounts "fixed-integer.ao"
import from FoundationNames,MathTypes,Profile,GenericCode,SingleInteger,Bool;
Count ==> SNat$NativeCounts;
import {scalarErrorMode:()->SingleInteger;} from Foreign C;
import {Bits128__Trunc64:Bits128$MachineNew->Bits64$MachineNew;} from Builtin;
if not bitStringMember(Bits128) then error "missing bitstring category";
x:Bits128:=probeRead("1")$Bits128;
position:Count:=if scalarErrorMode()=0 then 128@SingleInteger pretend Count else
    Bits128__Trunc64(pattern("1111111111111111111111111111111111111111111111111111111111111111")) pretend Count;
ignored:=bit?(x,position)$Bits128;
print<<"FAIL: invalid bit position returned"<<newline;
