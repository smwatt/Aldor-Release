-- Internal typed managed Box carrier witness.
#include "aldorstd"
BoxRef: DataType with {
    wrap: Integer -> %;
    unwrap: % -> Integer;
} == add {
    Rep == Box$MachineNew;
    R == Record(value:Integer);
    import from R;
    import {BoxRec:Rec$MachineNew -> Rep;
            UnboxRec:Rep -> Rec$MachineNew;} from Builtin;
    wrap(v:Integer):% == {
        r:R := [v]; per BoxRec(r pretend Rec$MachineNew);
    }
    unwrap(x:%):Integer == {
        r:R := UnboxRec(rep x) pretend R; r.value;
    }
}
