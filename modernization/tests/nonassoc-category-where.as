#include "aldor"
define Parent(n:MachineInteger):Category == with { f: % -> % };
define Child(T:with { #:MachineInteger }):Category == (Join(Parent(n)) with { g: % -> % } where {
 import from T, MachineInteger;
 n:MachineInteger == next(#$T);
});
