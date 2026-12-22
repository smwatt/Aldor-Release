#pile
#include "axllib.as"
macro SI == SingleInteger
import from SI

compiledARef: (SI, SI) -> SI == compiledA
compiledA(self: SI, n: SI): SI ==
        { if n = 0 then return 42;
          return (self pretend ((SI, SI, SI) -> SI))((compiledARef pretend SI), self, n - 1) }

ordinaryMixed(self: SI, n: SI): SI ==
        (self pretend ((SI, SI, SI) -> SI))((compiledARef pretend SI), self, n) + 1
