-- Zero is representable in Int1; publishing it is a separate compiler issue.
#include "axllib"
D:DataType with {0:%;} == add {
 Rep==Int1$MachineNew;
 import {Int1__MaxVal:()->Rep;} from Builtin;
 0:%==per Int1__MaxVal();
}
