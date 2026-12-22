-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
import from SingleInteger;
initialisations: SingleInteger := 0;
define LayoutIdentity: Category == DataType with { identity: % -> %; }
WideLayout: LayoutIdentity == add {
        Rep == Int128$MachineNew;
        free initialisations;
        initialisations := initialisations + 1;
        identity(x: %): % == x;
}
SmallLayout: LayoutIdentity == add {
        Rep == Int64$MachineNew;
        identity(x: %): % == x;
}
GenericLayout: LayoutIdentity == add {
        Rep == SingleInteger;
        identity(x: %): % == x;
}
AliasLayout: LayoutIdentity == add {
        Rep == GenericLayout;
        identity(x: %): % == x;
}
initialisationCount(): SingleInteger == initialisations;
OrdinaryLayout: Type == SingleInteger;

-- An erased Type boundary and an alias must retain the producer's carrier.
#library Forward "forward.ao"
import from Forward;
ForwardFloat: Type == forwardLayout(DFlo$Machine);
AliasFloat: Type == DFlo$Machine;
ForwardBox: Type == forwardLayout(Box$MachineNew);
AliasBox: Type == Box$MachineNew;
