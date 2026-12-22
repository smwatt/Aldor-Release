-- Reduced from dbg_ui.as: dependent import revisits an inferred field apply.
#include "aldor"

SelectorPackage(n: MachineInteger): with { value: MachineInteger; } == add {
    value: MachineInteger == n;
}

readField(s: Record(n: MachineInteger)): MachineInteger == {
    import from SelectorPackage(s.n);
    value;
}

import from MachineInteger, Record(n: MachineInteger);
r := [37];
assert(readField(r) = 37);
r.n := 91;
assert(readField(r) = 91);
