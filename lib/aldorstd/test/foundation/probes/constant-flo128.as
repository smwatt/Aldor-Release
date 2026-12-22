#include "axllib"
D:DataType with {0:%;1:%;} == add {
 Rep==Flo128$MachineNew;
 import {Flo128__Zero:()->Rep;Flo128__One:()->Rep;} from Builtin;
 0:%==per Flo128__Zero();1:%==per Flo128__One();
}
