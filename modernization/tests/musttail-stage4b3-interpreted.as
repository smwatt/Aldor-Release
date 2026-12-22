#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

interpretedInc(x: SI): SI == x + 1
interpretedApply(f: SI -> SI, x: SI): SI == f(x)
interpretedReturn(f: SI -> SI): SI -> SI == f
interpretedForward1(f: SI -> SI): SI -> SI == interpretedForward2(f)
interpretedForward2(f: SI -> SI): SI -> SI == f
interpretedChainB(c: (SI -> SI, SI) -> SI,
                  d: SI -> SI,
                  x: SI): SI == c(d, x) + 1

macro Step == (SI, SI, SI) -> SI
interpretedStep(other: Step, self: Step, n: SI): SI ==
        { if n = 0 then return 42;
          return other(self pretend SI, other pretend SI, n - 1) }
