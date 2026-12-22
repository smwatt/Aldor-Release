#include "aldor"
import from MachineInteger;
export { summedRange: MachineInteger -> MachineInteger;
         stridedRange: (MachineInteger, MachineInteger, MachineInteger) -> MachineInteger; };
summedRange(n: MachineInteger): MachineInteger == {
    s: MachineInteger := 0;
    for i in 0..n repeat s := s+i;
    s;
}
stridedRange(first: MachineInteger, last: MachineInteger, step: MachineInteger): MachineInteger == {
    s: MachineInteger := 0;
    for i in first..last by step repeat s := s+i;
    s;
}
