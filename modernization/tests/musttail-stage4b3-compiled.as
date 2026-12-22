#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

compiledInc(x: SI): SI == x + 2
compiledApply(f: SI -> SI, x: SI): SI == f(x)
compiledReturn(f: SI -> SI): SI -> SI == f
compiledForward1(f: SI -> SI): SI -> SI == compiledForward2(f)
compiledForward2(f: SI -> SI): SI -> SI == f

compiledChainA(b: ((SI -> SI, SI) -> SI, SI -> SI, SI) -> SI,
               c: (SI -> SI, SI) -> SI,
               d: SI -> SI): SI == b(c, d, 40) + 1
compiledChainC(d: SI -> SI, x: SI): SI == d(x) + 1

macro Step == (SI, SI, SI) -> SI
compiledStep(other: Step, self: Step, n: SI): SI ==
        { if n = 0 then return 42;
          return other(self pretend SI, other pretend SI, n - 1) }
