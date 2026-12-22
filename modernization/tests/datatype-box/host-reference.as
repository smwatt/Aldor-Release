-- Hosted reference witness uses only supported bootstrap library operations.
#include "axllib"
BoxRef: DataType with {
    wrap: SingleInteger -> %;
    unwrap: % -> SingleInteger;
    update!: (%,SingleInteger) -> SingleInteger;
} == add {
    Rep == Box$MachineNew;
    R == Record(value:SingleInteger); import from R;
    import {BoxRec:Rec$MachineNew -> Rep;
            UnboxRec:Rep -> Rec$MachineNew;} from Builtin;
    wrap(v:SingleInteger):% == {r:R:=[v];per BoxRec(r pretend Rec$MachineNew);}
    unwrap(x:%):SingleInteger == {r:R:=UnboxRec(rep x) pretend R;r.value;}
    update!(x:%,v:SingleInteger):SingleInteger == {
        r:R:=UnboxRec(rep x) pretend R;r.value:=v;
    }
}
