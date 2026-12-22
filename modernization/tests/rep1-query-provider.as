#include "axllib"
import {
        SFixBits: () -> IntW$MachineNew;
        SFloBits: () -> IntW$MachineNew;
} from Builtin;

fixBits(): SingleInteger == SFixBits() pretend SingleInteger;
floBits(): SingleInteger == SFloBits() pretend SingleInteger;
indirectFixBits(): SingleInteger == {
        query: () -> IntW$MachineNew := SFixBits;
        query() pretend SingleInteger;
}
