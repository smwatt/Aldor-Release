#include "aldor"
import from Machine;
import { ArrElt: (Arr, SInt) -> Word } from Builtin;
f(a:Word,n:SInt):Word == ArrElt((a) pretend Arr, n);
g(a:Word,n:SInt):Word == ArrElt(((a) pretend Arr), n);
